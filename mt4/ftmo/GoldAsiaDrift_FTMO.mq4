//+------------------------------------------------------------------+
//|                                          GoldAsiaDrift_FTMO.mq4  |
//|  FTMO version: account guard (4%/day, 8.5% total), news buffer.  |
//|  Long gold during Asian hours, flat the rest of the day.         |
//|                                                                  |
//|  Buy  : 01:00 server time  (= 7:00 AM Philippines)               |
//|  Sell : 10:00 server time  (= 4:00 PM Philippines)               |
//|  Every Monday-Friday. 3% safety stop. Closed before rollover,    |
//|  so no swap is paid.                                             |
//|                                                                  |
//|  Research (1x notional, $0.30 spread, 2015-2026):                |
//|    +7.3%/yr, Sharpe 0.90, t=3.1, 8 of 12 years positive,         |
//|    worst drawdown 15.7%.                                         |
//|  BUT: failed the pre-registered holdout (2015-2022: Sharpe 0.36, |
//|  4/8 years). Profits come mostly from gold rising over time.     |
//|  Best educated guess, NOT a validated edge.                      |
//+------------------------------------------------------------------+
#property strict
#property version "1.20"

input double   Leverage          = 1.0;    // Position value as a multiple of equity (1.0 = no leverage)
input double   MaxLeverage       = 3.0;    // Skip if even the minimum lot is more than this x equity
input double   StopPercent       = 3.0;    // Safety stop, % below entry price
input int      EntryHour         = 1;      // Server hour to buy  (1 = 7 AM PHT)
input int      EntryMinute       = 7;      // Minute to buy (FTMO gold trading opens at 01:05 server)
input int      ExitHour          = 10;     // Server hour to sell (10 = 4 PM PHT)
input int      EntryWindowMin    = 30;     // Only buy within this many minutes after EntryHour
input int      MaxSpreadPoints   = 60;     // Skip the day if spread is wider at entry
input int      SlippagePoints    = 30;
input int      MagicNumber       = 770111;

//+------------------------------------------------------------------+
//| FTMO guard (shared logic, identical in both FTMO EAs)            |
//|  - Records the account balance at the first tick of each server  |
//|    day in a terminal global variable shared by all EAs.          |
//|  - Blocks new trades and closes this EA's trades if equity falls |
//|    DailyStopPct below that day-start balance, or MaxStopPct      |
//|    below the challenge's initial balance.                        |
//|  - Blocks opening/closing within NewsBufferMin of listed times.  |
//+------------------------------------------------------------------+
input string   _ftmo_             = "---- FTMO guard ----";
input bool     UseFtmoGuard       = true;
input double   InitialBalance     = 10000;  // Challenge starting balance (FTMO limits are measured from this)
input double   DailyStopPct       = 4.0;    // Stop for the day at -4% (FTMO limit is -5%)
input double   MaxStopPct         = 8.5;    // Stop completely at -8.5% (FTMO limit is -10%)
input int      NewsBufferMin      = 3;      // No opening/closing within this many minutes of a news time
input string   NewsTimes          = "15:30,17:00"; // Server times of daily high-impact US releases (8:30 & 10:00 NY)

double FtmoDayStartBalance()
{
   datetime now = TimeCurrent();
   string key = "FTMO_DAYSTART_" + IntegerToString((int)(now - (now % 86400)));
   if(!GlobalVariableCheck(key)) GlobalVariableSet(key, AccountBalance());
   return(GlobalVariableGet(key));
}

bool FtmoInNews()
{
   if(NewsBufferMin <= 0 || StringLen(NewsTimes) == 0) return(false);
   string parts[];
   int n = StringSplit(NewsTimes, ',', parts);
   datetime now = TimeCurrent();
   datetime day = now - (now % 86400);
   for(int i = 0; i < n; i++)
   {
      string p = parts[i];
      StringTrimLeft(p); StringTrimRight(p);
      int c = StringFind(p, ":");
      if(c < 0) continue;
      int hh = (int)StringToInteger(StringSubstr(p, 0, c));
      int mm = (int)StringToInteger(StringSubstr(p, c + 1));
      datetime t = day + hh * 3600 + mm * 60;
      if(MathAbs((double)(now - t)) <= NewsBufferMin * 60) return(true);
   }
   return(false);
}

// true = account is at a stop level: no new trades, and this EA flattens
bool FtmoStopped()
{
   if(!UseFtmoGuard) return(false);
   double eq = AccountEquity();
   double dayStart = FtmoDayStartBalance();
   if(eq <= dayStart * (1.0 - DailyStopPct / 100.0)) return(true);
   if(InitialBalance > 0 && eq <= InitialBalance * (1.0 - MaxStopPct / 100.0)) return(true);
   return(false);
}

void FtmoCloseOwn(int magic)
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES)) continue;
      if(OrderSymbol() != Symbol() || OrderMagicNumber() != magic) continue;
      RefreshRates();
      double px = (OrderType() == OP_BUY) ? Bid : Ask;
      if(!OrderClose(OrderTicket(), OrderLots(), px, 30, clrOrange))
         PrintFormat("FTMO guard close failed #%d: error %d", OrderTicket(), GetLastError());
      else
         PrintFormat("FTMO guard: closed #%d (equity %.2f)", OrderTicket(), AccountEquity());
   }
}

datetime tradedDay = 0;

//+------------------------------------------------------------------+
//| GoldNotify (shared by all GoldBots EAs)                          |
//|  - Telegram message when this EA opens or closes a trade         |
//|  - Nightly summary at 1:05 AM PHT (19:05 server), weekly Friday  |
//|  - Heartbeat every 5 min so GitHub Actions can raise an alarm if |
//|    MT4 / laptop / internet / AutoTrading goes down               |
//| Setup (once per PC): run C:\dev\GoldBots\setup_telegram.ps1      |
//|  -> writes Common\Files\goldbots_notify.ini (TG_TOKEN, CHAT_ID)  |
//| MT4: Tools > Options > Expert Advisors > tick "Allow WebRequest  |
//|  for listed URL" and add https://api.telegram.org                |
//+------------------------------------------------------------------+
input string   _notify_           = "---- Telegram alerts ----";
input bool     UseNotify          = true;   // Telegram trade alerts
input bool     SendHeartbeat      = true;   // MT4-alive signal for the offline alarm
input bool     SendDailySummary   = false; // nightly + weekly summary (one EA per account)
input double   GoalBalance        = 11000;  // shown in the summary as progress

string   gTgToken = "", gTgChat = "", gAcct = "";
int      gKnown[];
datetime gLastHb = 0, gSummaryDay = 0, gGuardDay = 0;

string E2(int hi, int lo) { return(ShortToString((ushort)hi) + ShortToString((ushort)lo)); }

string NTrim(string s)
{
   int a = 0, b = StringLen(s) - 1;
   while(a <= b && (StringGetCharacter(s, a) <= 32)) a++;
   while(b >= a && (StringGetCharacter(s, b) <= 32)) b--;
   if(b < a) return("");
   return(StringSubstr(s, a, b - a + 1));
}

string NAcct()
{
   string c = AccountCompany();
   if(StringFind(c, "FTMO") >= 0) return("FTMO");
   if(StringFind(c, "XM") >= 0 || StringFind(c, "Trading Point") >= 0) return("XM");
   return("ACCT" + IntegerToString(AccountNumber()));
}

void NotifyInit()
{
   gAcct = NAcct();
   int h = FileOpen("goldbots_notify.ini", FILE_READ | FILE_TXT | FILE_COMMON | FILE_ANSI);
   if(h == INVALID_HANDLE)
      Print("GoldNotify: goldbots_notify.ini not found (run C:\\dev\\GoldBots\\setup_telegram.ps1). Alerts off.");
   else
   {
      while(!FileIsEnding(h))
      {
         string line = NTrim(FileReadString(h));
         int eq = StringFind(line, "=");
         if(eq <= 0) continue;
         string k = NTrim(StringSubstr(line, 0, eq));
         string v = NTrim(StringSubstr(line, eq + 1));
         if(k == "TG_TOKEN")   gTgToken = v;
         if(k == "TG_CHAT_ID") gTgChat  = v;
      }
      FileClose(h);
   }
   // remember trades already open, so a restart doesn't re-announce them
   ArrayResize(gKnown, 0);
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber)
      {
         int n = ArraySize(gKnown); ArrayResize(gKnown, n + 1); gKnown[n] = OrderTicket();
      }
   datetime d0 = TimeCurrent() - (TimeCurrent() % 86400);
   gSummaryDay = (TimeCurrent() >= d0 + 19 * 3600 + 5 * 60) ? d0 : d0 - 86400;   // skip only if tonight's is already past
   EventSetTimer(60);
}

string NHex(int c) { string d = "0123456789ABCDEF"; return(StringSubstr(d, c / 16, 1) + StringSubstr(d, c % 16, 1)); }

string NUrl(string s)
{
   uchar u[];
   int n = StringToCharArray(s, u, 0, WHOLE_ARRAY, CP_UTF8);
   string out = "";
   for(int i = 0; i < n; i++)
   {
      int c = u[i];
      if(c == 0) break;
      if((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-' || c == '_' || c == '.' || c == '~')
         out += CharToString((uchar)c);
      else
         out += "%" + NHex(c);
   }
   return(out);
}

int NPost(string method, string params)
{
   if(IsTesting() || StringLen(gTgToken) == 0) return(-2);
   string url = "https://api.telegram.org/bot" + gTgToken + "/" + method;
   char data[], res[]; string rh;
   StringToCharArray(params, data, 0, StringLen(params));
   int code = -1;
   // Up to 3 tries: retry on network errors, HTTP 429 (rate limit) and 5xx. Not on 4060 (URL not allowed) or other 4xx.
   for(int attempt = 1; attempt <= 3; attempt++)
   {
      ResetLastError();
      code = WebRequest("POST", url, "Content-Type: application/x-www-form-urlencoded\r\n", 5000, data, res, rh);
      int err = GetLastError();
      if(code == 200) return(code);
      if(code == -1 && err == 4060)
      {
         Print("GoldNotify: web request not allowed. Add https://api.telegram.org in Tools > Options > Expert Advisors.");
         return(code);
      }
      bool retry = (code == -1 || code == 429 || code >= 500);
      if(code == -1) PrintFormat("GoldNotify: %s try %d failed, error %d", method, attempt, err);
      else           PrintFormat("GoldNotify: %s try %d Telegram HTTP %d", method, attempt, code);
      if(!retry || attempt == 3) break;
      Sleep(2000 * attempt);   // 2 s, then 4 s
   }
   return(code);
}

void TgSend(string text)
{
   if(!UseNotify || StringLen(gTgChat) == 0) return;
   NPost("sendMessage", "chat_id=" + NUrl(gTgChat) + "&disable_web_page_preview=true&text=" + NUrl(text));
}

// Heartbeat: stored in the bot's short description for a per-account language code,
// read by the GitHub Actions watchdog. Only sent while MT4 is connected and AutoTrading is on.
void NHeartbeat()
{
   if(!SendHeartbeat || IsTesting()) return;
   if(gLastHb > 0 && TimeLocal() - gLastHb < 300) return;
   if(!IsConnected() || !IsExpertEnabled()) return;
   gLastHb = TimeLocal();
   string lang = (gAcct == "FTMO") ? "ab" : "aa";
   int open = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderType() <= OP_SELL) open++;
   // format read by watchdog: hb <unix> <ACCT> bal=<balance> eq=<equity> open=<market orders on account>
   NPost("setMyShortDescription", "language_code=" + lang + "&short_description=" + NUrl("hb " + IntegerToString((int)TimeGMT()) + " " + gAcct +
         " bal=" + DoubleToString(AccountBalance(), 2) + " eq=" + DoubleToString(AccountEquity(), 2) + " open=" + IntegerToString(open)));
}

// Money put in (deposits minus withdrawals) = sum of balance entries in account history.
// Needs the Account History tab set to "All History".
double NStartBal()
{
   double s = 0;
   for(int i = OrdersHistoryTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_HISTORY) && OrderType() == 6) s += OrderProfit();
   return(s);
}

string NMoney(double v) { return((v < 0 ? "-$" : "+$") + DoubleToString(MathAbs(v), 2)); }

// Why a (selected, closed) order closed. The broker tags server-side SL/TP closes with
// "[sl]" / "[tp]" in the comment; otherwise judge by price, allowing for slippage PAST the level.
string NCloseWhy()
{
   string cm = OrderComment(); StringToLower(cm);
   if(StringFind(cm, "[tp]") >= 0) return("hit TAKE PROFIT");
   if(StringFind(cm, "[sl]") >= 0) return("hit STOP LOSS");
   double tol = 10 * Point, cp = OrderClosePrice(), sl = OrderStopLoss(), tp = OrderTakeProfit();
   bool buy = (OrderType() == OP_BUY);
   if(tp > 0 && (buy ? cp >= tp - tol : cp <= tp + tol)) return("hit TAKE PROFIT");
   if(sl > 0 && (buy ? cp <= sl + tol : cp >= sl - tol)) return("hit STOP LOSS");
   return("closed (time exit or manual)");
}

void NTrades()
{
   int cur[]; ArrayResize(cur, 0);
   double tv = MarketInfo(Symbol(), MODE_TICKVALUE), ts = MarketInfo(Symbol(), MODE_TICKSIZE);
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES) || OrderSymbol() != Symbol() || OrderMagicNumber() != MagicNumber) continue;
      if(OrderType() > OP_SELL) continue;
      int t = OrderTicket();
      int n = ArraySize(cur); ArrayResize(cur, n + 1); cur[n] = t;
      bool known = false;
      for(int k = 0; k < ArraySize(gKnown); k++) if(gKnown[k] == t) { known = true; break; }
      if(known) continue;
      string dir = (OrderType() == OP_BUY) ? "BUY" : "SELL";
      string risk = "";
      if(OrderStopLoss() > 0 && ts > 0)
      {
         double r = OrderLots() * MathAbs(OrderOpenPrice() - OrderStopLoss()) * tv / ts;
         risk = "\nRisk if stop is hit: $" + DoubleToString(r, 2) + " (" + DoubleToString(100.0 * r / MathMax(AccountBalance(), 0.01), 1) + "%)";
      }
      TgSend((OrderType() == OP_BUY ? E2(0xD83D,0xDFE2) + " " : E2(0xD83D,0xDD34) + " ") + gAcct + " - " + WindowExpertName() + " opened " + dir + " " +
             DoubleToString(OrderLots(), 2) + " " + OrderSymbol() + " @ " + DoubleToString(OrderOpenPrice(), Digits) +
             "\nSL " + (OrderStopLoss() > 0 ? DoubleToString(OrderStopLoss(), Digits) : "none") +
             " - TP " + (OrderTakeProfit() > 0 ? DoubleToString(OrderTakeProfit(), Digits) : "none (time exit)") + risk);
   }
   for(int j = 0; j < ArraySize(gKnown); j++)
   {
      bool still = false;
      for(int m = 0; m < ArraySize(cur); m++) if(cur[m] == gKnown[j]) { still = true; break; }
      if(still) continue;
      if(!OrderSelect(gKnown[j], SELECT_BY_TICKET, MODE_HISTORY) || OrderCloseTime() == 0) continue;
      double pl = OrderProfit() + OrderSwap() + OrderCommission();
      string why = NCloseWhy();
      TgSend((pl >= 0 ? ShortToString(0x2705) + " " : ShortToString(0x274C) + " ") + gAcct + " - " + WindowExpertName() + " " + why + " " +
             (OrderType() == OP_BUY ? "BUY" : "SELL") + " " + DoubleToString(OrderLots(), 2) + " @ " +
             DoubleToString(OrderClosePrice(), Digits) + ": " + NMoney(pl) +
             "\nBalance: $" + DoubleToString(AccountBalance(), 2));
   }
   ArrayResize(gKnown, ArraySize(cur));
   for(int q = 0; q < ArraySize(cur); q++) gKnown[q] = cur[q];
}

double NClosedSince(datetime from, int &count)
{
   double s = 0; count = 0;
   for(int i = OrdersHistoryTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_HISTORY) || OrderType() > OP_SELL) continue;
      if(OrderCloseTime() < from) continue;
      s += OrderProfit() + OrderSwap() + OrderCommission(); count++;
   }
   return(s);
}

// Nightly at 19:05 server (1:05 AM PHT) Mon-Fri; Friday also reports the week.
void NSummary()
{
   if(!SendDailySummary || IsTesting()) return;
   datetime now = TimeCurrent();
   datetime day = now - (now % 86400);
   int dow = TimeDayOfWeek(now);
   if(dow < 1 || dow > 5 || day == gSummaryDay) return;
   if(now < day + 19 * 3600 + 5 * 60) return;
   gSummaryDay = day;
   int nd, nw;
   double pd = NClosedSince(day, nd);
   double pw = NClosedSince(day - (dow - 1) * 86400, nw);
   string msg = "" + E2(0xD83D,0xDCCA) + " " + gAcct + " nightly summary (" + TimeToString(now, TIME_DATE) + ")\n" +
                "Today: " + IntegerToString(nd) + " trade(s), " + NMoney(pd) + "\n" +
                "Balance: $" + DoubleToString(AccountBalance(), 2) + " - Equity: $" + DoubleToString(AccountEquity(), 2);
   if(GoalBalance > 0)
      { double st = NStartBal(); double need = GoalBalance - st; double made = AccountBalance() - st;
        if(st > 0 && need > 0)
           msg += "\nGoal $" + DoubleToString(GoalBalance, 0) + ": " + NMoney(made) + " of +$" + DoubleToString(need, 0) + " (" + DoubleToString(100.0 * made / need, 1) + "%)";
        else
           msg += "\nGoal $" + DoubleToString(GoalBalance, 0) + ": " + DoubleToString(100.0 * AccountBalance() / GoalBalance, 1) + "% there"; }
   if(dow == 5)
      msg += "\n\n" + E2(0xD83D,0xDDD3) + " This week: " + IntegerToString(nw) + " trade(s), " + NMoney(pw);
   TgSend(msg);
}

void NGuardAlert()
{
   datetime day = TimeCurrent() - (TimeCurrent() % 86400);
   if(gGuardDay == day) return;
   gGuardDay = day;
   TgSend(E2(0xD83D,0xDED1) + " " + gAcct + " safety guard triggered: equity $" + DoubleToString(AccountEquity(), 2) +
          ". Bots stopped for the day (or for good at -8.5%). Check the account.");
}

void OnTimer()
{
   NHeartbeat();
   NTrades();
   NSummary();
}

void OnDeinit(const int reason)
{
   EventKillTimer();
}
//+---------------------- end GoldNotify ----------------------------+

//+------------------------------------------------------------------+
int OnInit()
{
   PrintFormat("%s specs: ContractSize=%.2f MinLot=%.2f LotStep=%.2f MaxLot=%.2f",
               Symbol(), MarketInfo(Symbol(), MODE_LOTSIZE), MarketInfo(Symbol(), MODE_MINLOT),
               MarketInfo(Symbol(), MODE_LOTSTEP), MarketInfo(Symbol(), MODE_MAXLOT));
   NotifyInit();
   return(INIT_SUCCEEDED);
}

datetime DayStart(datetime t) { return(t - (t % 86400)); }

void OnTick()
{
   NTrades();
   NSummary();
   NHeartbeat();

   datetime now = TimeCurrent();
   datetime day = DayStart(now);

   if(FtmoStopped()) { NGuardAlert(); FtmoCloseOwn(MagicNumber); return; }
   bool news = FtmoInNews();

   // ---- exit: at ExitHour on the day the trade was opened (or any later time)
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES)) continue;
      if(OrderSymbol() != Symbol() || OrderMagicNumber() != MagicNumber) continue;
      datetime exitTime = DayStart(OrderOpenTime()) + ExitHour * 3600;
      if(now >= exitTime && !news)
      {
         RefreshRates();
         if(!OrderClose(OrderTicket(), OrderLots(), Bid, SlippagePoints, clrYellow))
            PrintFormat("Close failed #%d: error %d", OrderTicket(), GetLastError());
      }
   }
   if(CountOpenTrades() > 0) return;

   // ---- entry
   int dow = TimeDayOfWeek(now);
   if(dow < 1 || dow > 5) return;
   if(tradedDay == day) return;
   datetime entryTime = day + EntryHour * 3600 + EntryMinute * 60;
   if(now < entryTime || now >= entryTime + EntryWindowMin * 60) return;

   if(news) return;   // wait for the news buffer to pass (still inside the entry window)
   tradedDay = day;   // one decision per day
   if(MarketInfo(Symbol(), MODE_SPREAD) > MaxSpreadPoints) { Print("Skip: spread too wide"); return; }

   double lots = CalculateLots();
   if(lots <= 0) return;

   RefreshRates();
   double sl = NormalizeDouble(Ask * (1.0 - StopPercent / 100.0), Digits);
   int ticket = OrderSend(Symbol(), OP_BUY, lots, Ask, SlippagePoints, sl, 0, "AsiaDrift", MagicNumber, 0, clrDodgerBlue);
   if(ticket < 0) PrintFormat("OrderSend failed: error %d", GetLastError());
}

double CalculateLots()
{
   double equity   = AccountEquity();
   double contract = MarketInfo(Symbol(), MODE_LOTSIZE);
   double minLot   = MarketInfo(Symbol(), MODE_MINLOT);
   double maxLot   = MarketInfo(Symbol(), MODE_MAXLOT);
   double step     = MarketInfo(Symbol(), MODE_LOTSTEP);
   double mPerLot  = MarketInfo(Symbol(), MODE_MARGINREQUIRED);
   if(equity <= 0 || contract <= 0 || step <= 0 || Ask <= 0) return(0);

   double valuePerLot = Ask * contract;                    // account currency (USD) per 1.00 lot
   double lots = MathFloor(equity * Leverage / valuePerLot / step + 1e-8) * step;
   if(lots < minLot)
   {
      double lev = minLot * valuePerLot / equity;
      if(lev > MaxLeverage)
      {
         PrintFormat("Skip: min lot %.2f = %.1fx equity (cap %.1fx). Need about $%.0f equity.",
                     minLot, lev, MaxLeverage, minLot * valuePerLot / MaxLeverage);
         return(0);
      }
      lots = minLot;
   }
   if(lots > maxLot) lots = maxLot;
   if(mPerLot > 0 && lots * mPerLot > AccountFreeMargin() * 0.85) { Print("Skip: not enough free margin"); return(0); }
   lots = NormalizeDouble(lots, 2);
   PrintFormat("Sizing: equity=%.2f lots=%.2f value=%.2f (%.2fx)", equity, lots, lots * valuePerLot, lots * valuePerLot / equity);
   return(lots);
}

int CountOpenTrades()
{
   int n = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber) n++;
   return(n);
}
//+------------------------------------------------------------------+
