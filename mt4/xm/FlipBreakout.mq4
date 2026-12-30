//+------------------------------------------------------------------+
//| FlipBreakout.mq4 - daily breakout on several yen pairs with a    |
//| $5 account. A GAMBLE the user chose knowingly: about 3-9% to     |
//| reach $95, otherwise the balance most likely runs out (Round 36).|
//| Charts: EURJPYm#, GBPJPYm#, AUDJPYm#. 15% per trade (up to 25%   |
//| when the smallest lot forces it), 2x target, runs on XM's server.|
//+------------------------------------------------------------------+
#property strict
#define PAIRCAP MathMax(MaxPairs, 3)   // Dec 30: three pairs at the user's request; charts that saved MaxPairs=2 also use 3
#property version "1.00"

input bool     LiveTrading         = false;  // SAFETY: false = only log. YOU switch this to true.
input double   BoldTarget          = 95.0;   // Account goal ($100 = FTMO fee). At/above it: no new trades, skim alert
input double   BoldMaxRiskPct      = 15.0;   // Bold phase: max % of equity risked per trade
input string   BoldUntil           = "2030.01.01"; // Bold sizing until this date, then steady
input double   SteadyRiskPct       = 0.0;    // Risk % per trade after BoldUntil
input double   RiskPercent         = 10.0;   // TIER A risk %: NR7 day OR with the 12-month trend (after BoldUntil)
input double   RiskPercentNR7      = 25.0;   // TIER A+ risk %: NR7 day AND with the 12-month trend (after BoldUntil)
input bool     TradeEveryDay       = true;   // false = trade NR7 days only
input double   MaxRiskPercent      = 25.0;   // Skip if the minimum lot would risk more than this % of equity
input double   RewardR             = 2.0;    // Take profit = this x stop distance
input int      StartHour           = 2;      // No entries before this server hour (2 = 8 AM PHT)
input int      EndHour             = 23;     // No entries from here, and close open trade (23 = 5 AM PHT)
input int      MinStopPoints       = 100;    // Skip if stop < $1.00
input int      MaxStopPoints       = 30000;  // Skip if stop > $300.00
input int      MaxSpreadPoints     = 60;     // Wait while spread is wider than this
input int      SlippagePoints      = 30;
input int      MagicNumber         = 660041;
input bool     UsePendingOrders    = true;   // Place buy-stop/sell-stop at yesterday's high/low on FTMO's server (entries work while the laptop is off)
input bool     LaptopLight         = true;   // Dec 29 2026 (Round 21/21b): trades run to stop/target on XM's server, no OCO, no time exit; place whenever MT4 is on
input int      MaxPairs            = 2;      // LaptopLight: at most this many pairs with our trades/orders at once (caps correlated risk)
input double   PendingMaxRisk      = 100.0;  // (no cap on XM: the other pending is deleted as soon as one fills)

//+------------------------------------------------------------------+
//| FTMO guard (shared logic, identical in both FTMO EAs)            |
//|  - Records the account balance at the first tick of each server  |
//|    day in a terminal global variable shared by all EAs.          |
//|  - Blocks new trades and closes this EA's trades if equity falls |
//|    DailyStopPct below that day-start balance, or MaxStopPct      |
//|    below the challenge's initial balance.                        |
//|  - Blocks opening/closing within NewsBufferMin of listed times.  |
//+------------------------------------------------------------------+
input string   _ftmo_             = "---- FTMO guard (off on XM) ----";
input bool     UseFtmoGuard       = false;
input double   InitialBalance     = 10000;  // Challenge starting balance (FTMO limits are measured from this)
input double   DailyStopPct       = 4.0;    // Stop for the day at -4% (FTMO limit is -5%)
input double   MaxStopPct         = 8.5;    // Stop completely at -8.5% (FTMO limit is -10%)
input int      NewsBufferMin      = 0;      // No opening/closing within this many minutes of a news time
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
      if(OrderType() > OP_SELL) { if(!OrderDelete(OrderTicket())) PrintFormat("FTMO guard: delete pending #%d failed: %d", OrderTicket(), GetLastError()); continue; }
      RefreshRates();
      double px = (OrderType() == OP_BUY) ? Bid : Ask;
      if(!OrderClose(OrderTicket(), OrderLots(), px, 30, clrOrange))
         PrintFormat("FTMO guard close failed #%d: error %d", OrderTicket(), GetLastError());
      else
         PrintFormat("FTMO guard: closed #%d (equity %.2f)", OrderTicket(), AccountEquity());
   }
}


datetime nr7Day     = 0;      // day for which the NR7 check was done
bool     nr7Active  = false;  // today is a trade day (setup valid, no early breakout)
bool     rolling    = false;  // true = today uses the last-24h range (late laptop start)
bool     nr7Today   = false;  // yesterday was an NR7 day (bigger risk)
double   nr7High    = 0, nr7Low = 0;
datetime decidedDay = 0;      // day on which this EA already traded (or gave up)

//+------------------------------------------------------------------+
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
input bool     SendDailySummary   = true;   // nightly + weekly summary (one EA per account)
input double   GoalBalance        = 95;     // shown in the summary as progress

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
   for(int attempt = 0; attempt < 3; attempt++)   // Telegram drops ~1 request in a few hundred (error 5203): retry
   {
      if(attempt > 0) Sleep(1500);
      ResetLastError();
      code = WebRequest("POST", url, "Content-Type: application/x-www-form-urlencoded\r\n", 5000, data, res, rh);
      if(code != -1) break;
   }
   if(code == -1)
      PrintFormat("GoldNotify: web request failed, error %d. Add https://api.telegram.org in Tools > Options > Expert Advisors.", GetLastError());
   else if(code != 200)
      PrintFormat("GoldNotify: Telegram HTTP %d", code);
   return(code);
}

void TgSend(string text)
{
   if(!UseNotify || StringLen(gTgChat) == 0) return;
   NPost("sendMessage", "chat_id=" + NUrl(gTgChat) + "&disable_web_page_preview=true&text=" + NUrl(text));
}

// Heartbeat: stored in the bot's short description for a per-account language code,
// read by the GitHub Actions watchdog. Only sent while MT4 is connected and AutoTrading is on.
// Open market trades on this account (all bots), for the heartbeat
int NOpenCount()
{
   int n = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderType() <= OP_SELL) n++;
   return(n);
}

void NHeartbeat()
{
   if(!SendHeartbeat || IsTesting() || StringFind(Symbol(), "EURJPY") != 0) return;   // one heartbeat per account: the gold chart
   if(gLastHb > 0 && TimeLocal() - gLastHb < 300) return;
   if(!IsConnected() || !IsExpertEnabled()) return;
   gLastHb = TimeLocal();
   string lang = (gAcct == "FTMO") ? "ab" : "aa";
   NPost("setMyShortDescription", "language_code=" + lang + "&short_description=" + NUrl("hb " + IntegerToString((int)TimeGMT()) + " " + gAcct +
         " b=" + DoubleToString(AccountBalance(), 2) + " e=" + DoubleToString(AccountEquity(), 2) + " o=" + IntegerToString(NOpenCount())));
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
      string why = "closed";
      // Server marks SL/TP closes in the comment; otherwise allow for slippage past the level
      bool isBuy = (OrderType() == OP_BUY);
      double slip = 300 * Point;   // $3 on gold
      if(StringFind(OrderComment(), "[tp]") >= 0 ||
         (OrderTakeProfit() > 0 && (isBuy ? OrderClosePrice() >= OrderTakeProfit() - slip : OrderClosePrice() <= OrderTakeProfit() + slip)))
         why = "hit TAKE PROFIT";
      else if(StringFind(OrderComment(), "[sl]") >= 0 ||
         (OrderStopLoss() > 0 && (isBuy ? OrderClosePrice() <= OrderStopLoss() + slip : OrderClosePrice() >= OrderStopLoss() - slip)))
         why = "hit STOP LOSS";
      else why = "closed on time";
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
   if(!SendDailySummary || IsTesting() || StringFind(Symbol(), "EURJPY") != 0) return;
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
   PrintFormat("%s specs: ContractSize=%.2f MinLot=%.2f LotStep=%.2f TickValue=%.5f TickSize=%.5f",
               Symbol(), MarketInfo(Symbol(), MODE_LOTSIZE), MarketInfo(Symbol(), MODE_MINLOT),
               MarketInfo(Symbol(), MODE_LOTSTEP), MarketInfo(Symbol(), MODE_TICKVALUE), MarketInfo(Symbol(), MODE_TICKSIZE));
   PrintFormat("Flip inputs: Live=%s Target=%.2f BoldMaxRisk=%.1f%% BoldUntil=%s Steady=%.1f%% MaxRisk=%.1f%% RewardR=%.1f Pending=%s Start=%d End=%d Magic=%d", LiveTrading ? "YES" : "no (log only)", BoldTarget, BoldMaxRiskPct, BoldUntil, SteadyRiskPct, MaxRiskPercent, RewardR, UsePendingOrders ? "yes" : "no", StartHour, EndHour, MagicNumber);
   if(StringFind(Symbol(), "EURJPYm") != 0 && StringFind(Symbol(), "GBPJPYm") != 0 && StringFind(Symbol(), "AUDJPYm") != 0) { Alert("FlipBreakout is for EURJPYm#, GBPJPYm# and AUDJPYm# only"); return(INIT_FAILED); }
   decidedDay = 0; nr7Day = 0;   // re-check today after settings change (a day already broken is still skipped)
   NotifyInit();
   NHeartbeat();
   return(INIT_SUCCEEDED);
}


//+------------------------------------------------------------------+
// Bold sizing: % of equity to risk on the next trade (0 = no trade)
datetime gSkimAlertDay = 0;
double BoldRiskPct()
{
   double eq = AccountEquity();
   if(eq <= 0) return(0);
   if(eq >= BoldTarget * 0.97)
   {
      datetime d = TimeCurrent() - (TimeCurrent() % 86400);
      if(gSkimAlertDay != d)
      {
         gSkimAlertDay = d;
         PrintFormat("Target reached: equity %.2f >= %.2f -> no new trades. Flip finished.", eq, BoldTarget);
         TgSend("Flip done: equity $" + DoubleToString(eq, 2) + ". The bot has stopped. Good time to withdraw.");
      }
      return(0);
   }
   if(TimeCurrent() >= StringToTime(BoldUntil)) return(SteadyRiskPct);
   double pct = 100.0 * ((BoldTarget - eq) / RewardR) / eq;   // a 2R win lands on the target
   if(pct > BoldMaxRiskPct) pct = BoldMaxRiskPct;
   return(pct);
}

datetime DayStart(datetime t) { return(t - (t % 86400)); }

// Decide once per day (first tick at/after StartHour): was yesterday an NR7 day, and has price stayed inside?
void CheckNR7(datetime day)
{
   nr7Day = day; nr7Active = false; nr7Today = false; rolling = false;
   if(iTime(NULL, PERIOD_D1, 0) < day) { Print("NR7: today's D1 bar not available yet"); nr7Day = 0; return; }
   double r[8];
   for(int k = 1; k <= 7; k++)
   {
      double h = iHigh(NULL, PERIOD_D1, k), l = iLow(NULL, PERIOD_D1, k);
      if(h <= 0 || l <= 0) { Print("NR7: D1 history missing"); nr7Day = 0; return; }
      r[k] = h - l;
   }
   bool nr7 = true;
   for(int k = 2; k <= 7; k++) if(!(r[1] < r[k])) { nr7 = false; break; }
   nr7High = iHigh(NULL, PERIOD_D1, 1); nr7Low = iLow(NULL, PERIOD_D1, 1);
   if(!nr7 && !TradeEveryDay) { PrintFormat("NR7: no setup today (yesterday range %.2f)", r[1]); return; }
   nr7Today = nr7;
   double hiToday = iHigh(NULL, PERIOD_D1, 0), loToday = iLow(NULL, PERIOD_D1, 0);
   if((hiToday >= nr7High || loToday <= nr7Low) && LaptopLight)
   {
      // Laptop came on late (Round 37): use the last 24 trading hours' range instead of skipping the day
      int ih = iHighest(NULL, PERIOD_M5, MODE_HIGH, 288, 0), il = iLowest(NULL, PERIOD_M5, MODE_LOW, 288, 0);
      double h24 = ih >= 0 ? iHigh(NULL, PERIOD_M5, ih) : 0, l24 = il >= 0 ? iLow(NULL, PERIOD_M5, il) : 0;
      datetime t0 = iTime(NULL, PERIOD_M5, 0), t287 = iTime(NULL, PERIOD_M5, 287);
      if(h24 <= 0 || l24 <= 0 || t0 < TimeCurrent() - 900 || t287 <= 0 || t287 < TimeCurrent() - 5 * 86400 || h24 < hiToday - Point || l24 > loToday + Point)
      { Why("loading 5-minute history"); nr7Day = 0; return; }
      nr7High = h24; nr7Low = l24; nr7Today = false; rolling = true; nr7Active = true;
      PrintFormat("Late start: yesterday's range already broken, using the last 24h range (high %.3f / low %.3f)", h24, l24);
      return;
   }
   if(hiToday >= nr7High || loToday <= nr7Low)
   {
      PrintFormat("Breakout: price already broke yesterday's range (%.2f) before %02d:00 -> skip day", r[1], StartHour);
      return;
   }
   nr7Active = true;
   PrintFormat("Breakout: armed%s. Yesterday range %.2f (high %.2f / low %.2f), bold risk %.1f%%.", nr7 ? " (NR7 day)" : "", r[1], nr7High, nr7Low, BoldRiskPct());
}

//+------------------------------------------------------------------+
void OnTick()
{
   NTrades();
   NSummary();
   NHeartbeat();

   if(FtmoStopped()) { NGuardAlert(); FtmoCloseOwn(MagicNumber); return; }

   if(LaptopLight)
   {
      if(CountOpenTrades() > 0) { Why("trade running to its stop/target"); return; }   // no OCO, no time exit
      if(CountPendings() == 0 && PairsBusy() >= PAIRCAP) { Why(StringFormat("%d pairs already busy", PAIRCAP)); return; }
   }
   else
   {
      if(CountOpenTrades() > 0) { DeletePendings("trade filled"); CloseAtSessionEnd(); return; }
      if(OtherBotTradeOpen()) { if(CountPendings() > 0) DeletePendings("another bot has a trade open"); Why("another bot has a trade open"); return; }
   }
   if(UsePendingOrders) { ManagePendings(); return; }

   datetime now = TimeCurrent();
   int dow = TimeDayOfWeek(now);
   if(dow < 1 || dow > 5) return;
   datetime day = DayStart(now);
   if(TimeHour(now) < StartHour || TimeHour(now) >= EndHour) return;
   if(decidedDay == day) { Why("decided for today"); return; }
   if(nr7Day != day) CheckNR7(day);
   if(!nr7Active) return;

   RefreshRates();
   int dir = 0;
   if(Bid >= nr7High)      dir = 1;
   else if(Bid <= nr7Low)  dir = -1;
   if(dir == 0) return;

   if(FtmoInNews()) return;                                         // wait out the news buffer
   if(MarketInfo(Symbol(), MODE_SPREAD) > MaxSpreadPoints) return;  // wait for a normal spread

   decidedDay = day;                                                // first break of the day: act once
   double eb   = Bid;                                               // trigger price (bid), as in the backtest
   double stop = (dir > 0) ? nr7Low : nr7High;
   double R    = (dir > 0) ? eb - nr7Low : nr7High - eb;
   double fill = (dir > 0) ? Ask : Bid;
   int stopPts = (int)MathRound(MathAbs(fill - stop) / Point);
   if(R <= 0 || stopPts < MinStopPoints || stopPts > MaxStopPoints)
   {
      PrintFormat("NR7 skip: stop %d pts outside %d..%d", stopPts, MinStopPoints, MaxStopPoints);
      return;
   }
   double tp = (dir > 0) ? eb + RewardR * R : eb - RewardR * R;
   double bp = BoldRiskPct();
   if(bp <= 0) return;
   double lots = CalculateLots(stopPts, bp);
   if(lots <= 0) return;
   SendWithLevels(dir > 0 ? OP_BUY : OP_SELL, lots, stop, tp, dir > 0 ? (nr7Today ? "NR7 Buy" : "Breakout Buy") : (nr7Today ? "NR7 Sell" : "Breakout Sell"), dir > 0 ? clrDodgerBlue : clrCrimson);
}

//+------------------------------------------------------------------+
void CloseAtSessionEnd()
{
   if(FtmoInNews()) return;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES)) continue;
      if(OrderSymbol() != Symbol() || OrderMagicNumber() != MagicNumber) continue;
      datetime tradeEnd = DayStart(OrderOpenTime()) + EndHour * 3600;
      if(TimeCurrent() < tradeEnd) continue;
      RefreshRates();
      double px = (OrderType() == OP_BUY) ? Bid : Ask;
      if(!OrderClose(OrderTicket(), OrderLots(), px, SlippagePoints, clrYellow))
         PrintFormat("Time-exit close failed #%d: error %d", OrderTicket(), GetLastError());
   }
}

//+------------------------------------------------------------------+
double CalculateLots(int slPoints, double riskPct)
{
   double equity       = AccountEquity();
   double tickValue    = MarketInfo(Symbol(), MODE_TICKVALUE);
   double tickSize     = MarketInfo(Symbol(), MODE_TICKSIZE);
   double lotStep      = MarketInfo(Symbol(), MODE_LOTSTEP);
   double minLot       = MarketInfo(Symbol(), MODE_MINLOT);
   double marginPerLot = MarketInfo(Symbol(), MODE_MARGINREQUIRED);
   if(equity <= 0 || tickValue <= 0 || tickSize <= 0 || lotStep <= 0 || marginPerLot <= 0) return(0);

   double lossPerLot = slPoints * tickValue * (Point / tickSize);
   double lots       = MathFloor((equity * riskPct / 100.0) / lossPerLot / lotStep + 1e-8) * lotStep;
   double maxByMargin = (AccountFreeMargin() * 0.85) / marginPerLot;
   if(lots > maxByMargin) lots = MathFloor(maxByMargin / lotStep) * lotStep;

   if(lots < minLot)
   {
      double pct = 100.0 * minLot * lossPerLot / equity;
      if(pct > MaxRiskPercent || minLot > maxByMargin)
      {
         PrintFormat("Skip: min lot %.2f would risk %.2f (%.1f%% of equity), cap %.1f%%", minLot, minLot * lossPerLot, pct, MaxRiskPercent);
         return(0);
      }
      lots = minLot;
   }
   lots = NormalizeDouble(lots, 2);
   PrintFormat("Sizing: equity=%.2f stop=%d pts lots=%.2f riskAtSL=%.2f (%.2f%%)",
               equity, slPoints, lots, lots * lossPerLot, 100.0 * lots * lossPerLot / equity);
   return(lots);
}


//+------------------------------------------------------------------+
// Market order with absolute stop / target prices, split if above the max lot
void SendWithLevels(int cmd, double totalLots, double sl, double tp, string comment, color clr)
{
   if(!LiveTrading) return;
   double maxLot  = MarketInfo(Symbol(), MODE_MAXLOT);
   double minLot  = MarketInfo(Symbol(), MODE_MINLOT);
   double lotStep = MarketInfo(Symbol(), MODE_LOTSTEP);
   double remaining = totalLots;
   while(remaining >= minLot - 1e-8)
   {
      double chunk = NormalizeDouble(MathFloor(MathMin(remaining, maxLot) / lotStep + 1e-8) * lotStep, 2);
      if(chunk < minLot) break;
      int ticket = -1;
      for(int attempt = 0; attempt < 3 && ticket < 0; attempt++)
      {
         RefreshRates();
         double price = (cmd == OP_BUY) ? Ask : Bid;
         ticket = OrderSend(Symbol(), cmd, chunk, NormalizeDouble(price, Digits), SlippagePoints,
                            NormalizeDouble(sl, Digits), NormalizeDouble(tp, Digits), comment, MagicNumber, 0, clr);
         if(ticket < 0)
         {
            int err = GetLastError();
            PrintFormat("OrderSend %.2f lots failed (attempt %d): error %d", chunk, attempt + 1, err);
            if(err != ERR_REQUOTE && err != ERR_PRICE_CHANGED && err != ERR_OFF_QUOTES &&
               err != ERR_SERVER_BUSY && err != ERR_TRADE_CONTEXT_BUSY) break;
            Sleep(500);
         }
      }
      if(ticket < 0) { PrintFormat("Split order stopped: %.2f lots not opened", remaining); break; }
      remaining = NormalizeDouble(remaining - chunk, 2);
   }
}

//+------------------------------------------------------------------+
int CountOpenTrades()      // market positions only (pending orders are not trades yet)
{
   int count = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber && OrderType() <= OP_SELL)
         count++;
   return(count);
}

bool OtherBotTradeOpen()   // e.g. the pyramid moonshot: don't stack two all-in bets
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderMagicNumber() != MagicNumber && OrderType() <= OP_SELL)
         return(true);
   return(false);
}


// LaptopLight: number of OTHER symbols that have a GoldBold trade or pending order (magics 660033-660039)
int PairsBusy()
{
   string seen = "|";
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES)) continue;
      int mg = OrderMagicNumber();
      if(mg < 660041 || mg > 660049 || OrderSymbol() == Symbol()) continue;
      if(StringFind(seen, "|" + OrderSymbol() + "|") < 0) seen = seen + OrderSymbol() + "|";
   }
   int n = 0;
   for(int k = 0; k < StringLen(seen); k++) if(StringGetCharacter(seen, k) == '|') n++;
   return(n - 1);
}

int CountPendings()
{
   int count = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber && OrderType() > OP_SELL)
         count++;
   return(count);
}

void DeletePendings(string why)
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES)) continue;
      if(OrderSymbol() != Symbol() || OrderMagicNumber() != MagicNumber || OrderType() <= OP_SELL) continue;
      int tk = OrderTicket();
      if(OrderDelete(tk)) PrintFormat("Pending #%d deleted (%s)", tk, why);
      else PrintFormat("Pending #%d delete failed: %d", tk, GetLastError());
   }
}

//+------------------------------------------------------------------+
// Pending-order mode: at the start of a trade day place a buy stop at yesterday's high and a sell stop at
// yesterday's low, each with its stop at the other side and a RewardR target. They sit on the broker's server,
// so the entry happens even if MT4 is offline. When one fills, the other is deleted on the next tick; at EndHour
// unfilled orders are deleted. If MT4 is offline all day both could fill - each side's risk is capped at
// PendingMaxRisk so even that stays inside FTMO's 5% daily limit.

// Tiered sizing after the bold phase (Dec 22 2026): bet big only on the strongest setups.
// NR7 days ~3x edge; trades WITH the 12-month trend +0.060R vs +0.016R against (Rounds 8/12).
bool TrendAgrees(int dir)
{
   double now = iClose(NULL, PERIOD_D1, 1), past = iClose(NULL, PERIOD_D1, 253);
   if(now <= 0 || past <= 0) return(false);
   return(dir > 0 ? now > past : now < past);
}
double SideRiskPct(int dir)
{
   double base = BoldRiskPct();
   if(base <= 0) return(0);
   if(TimeCurrent() < StringToTime(BoldUntil)) return(base);        // bold phase: unchanged
   bool tr = TrendAgrees(dir);
   if(nr7Today && tr) return(RiskPercentNR7);                       // A+
   if(nr7Today || tr) return(RiskPercent);                          // A
   return(SteadyRiskPct);                                           // normal
}

string gLastWhy = "";
void Why(string w) { if(w != gLastWhy) { gLastWhy = w; Print("Waiting: ", w); } }   // logs each new reason once

// true if this pair already had an order placed or a trade opened today (survives MT4 restarts)
bool UsedToday(datetime day)
{
   for(int pass = 0; pass < 2; pass++)
      for(int i = (pass ? OrdersTotal() : OrdersHistoryTotal()) - 1; i >= 0; i--)
         if(OrderSelect(i, SELECT_BY_POS, pass ? MODE_TRADES : MODE_HISTORY) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber && OrderOpenTime() >= day) return(true);
   return(false);
}
void ManagePendings()
{
   datetime now = TimeCurrent();
   datetime day = DayStart(now);
   int dow = TimeDayOfWeek(now);
   int pend = CountPendings();
   if(LaptopLight && pend > 0) return;                              // the broker expires our orders; nothing to manage
   if(dow < 1 || dow > 5 || TimeHour(now) < StartHour || TimeHour(now) >= EndHour)
   {
      if(pend > 0) DeletePendings("outside trading hours");
      Why("outside trading hours");
      return;
   }
   if(pend > 0)
   {
      // orders from an earlier day are stale
      for(int i = OrdersTotal() - 1; i >= 0; i--)
         if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber &&
            OrderType() > OP_SELL && DayStart(OrderOpenTime()) < day)
         { DeletePendings("left from an earlier day"); break; }
      return;
   }
   if(decidedDay == day) { Why("decided for today"); return; }
   if(LaptopLight && UsedToday(day)) { decidedDay = day; Why("already had a setup today"); return; }
   if(nr7Day != day) CheckNR7(day);
   if(nr7Day != day) return;                                        // data still loading: retry on the next tick
   if(!nr7Active) { decidedDay = day; return; }
   if(FtmoInNews()) { Why("news window"); return; }
   if(MarketInfo(Symbol(), MODE_SPREAD) > MaxSpreadPoints) { Why("spread too wide"); return; }
   RefreshRates();
   if(Bid >= nr7High || Bid <= nr7Low) { Why("price outside the range"); return; }          // already broken this tick: the market-order path is not used in pending mode

   // one chart at a time: take a 30-second lock, then re-check that no other pair is busy
   string lk = "FLIP_LOCK"; if(!GlobalVariableCheck(lk)) GlobalVariableSet(lk, 0);
   double lv = GlobalVariableGet(lk), tn = (double)TimeLocal();
   if(MathAbs(tn - lv) < 30 || !GlobalVariableSetOnCondition(lk, tn, lv)) return;
   if(PairsBusy() >= PAIRCAP) { Why("other pair is busy"); return; }

   decidedDay = day;
   double spread = Ask - Bid;
   double risk = MathMin(BoldRiskPct(), PendingMaxRisk);
   if(risk <= 0) { Why("risk 0 (target reached?)"); return; }
   double stopLvl = MarketInfo(Symbol(), MODE_STOPLEVEL) * Point;
   datetime expiry = rolling ? TimeCurrent() + 86400 : day + EndHour * 3600;

   // BUY STOP: fills when Ask reaches the high + spread (i.e. Bid touches the high, as in the backtest)
   double bEntry = NormalizeDouble(nr7High + spread, Digits);
   double bSL = NormalizeDouble(nr7Low, Digits);
   double bR = nr7High - nr7Low;
   double bTP = NormalizeDouble(nr7High + RewardR * bR, Digits);
   // SELL STOP: fills when Bid reaches the low
   double sEntry = NormalizeDouble(nr7Low, Digits);
   double sSL = NormalizeDouble(nr7High + spread, Digits);
   double sTP = NormalizeDouble(nr7Low - RewardR * bR, Digits);

   int stopPts = (int)MathRound((bEntry - bSL) / Point);
   if(stopPts < MinStopPoints || stopPts > MaxStopPoints) { PrintFormat("Pending skip: stop %d pts outside %d..%d", stopPts, MinStopPoints, MaxStopPoints); return; }
   if(bEntry - Ask < stopLvl || Bid - sEntry < stopLvl) { decidedDay = 0; Why("too close to broker stop level"); return; }   // too close to price for the broker; try next tick
   double rB = MathMin(SideRiskPct(1), PendingMaxRisk), rS = MathMin(SideRiskPct(-1), PendingMaxRisk);
   double lotsB = CalculateLots(stopPts, rB), lotsS = CalculateLots(stopPts, rS);
   if(lotsB <= 0 && lotsS <= 0) { Why(StringFormat("lots 0 (stop %d pts, risk %.1f%%/%.1f%%)", stopPts, rB, rS)); return; }
   string tag = rolling ? "24h" : nr7Today ? "NR7" : "Breakout";
   if(lotsB > 0) PlacePending(OP_BUYSTOP, lotsB, bEntry, bSL, bTP, expiry, tag + " BuyStop", clrDodgerBlue);
   if(lotsS > 0) PlacePending(OP_SELLSTOP, lotsS, sEntry, sSL, sTP, expiry, tag + " SellStop", clrCrimson);
   PrintFormat("Pending orders placed: buy stop %.3f (%.2f lots, %.0f%% risk) / sell stop %.3f (%.2f lots, %.0f%% risk)%s, trend %s", bEntry, lotsB, rB, sEntry, lotsS, rS, nr7Today ? " NR7" : "", TrendAgrees(1) ? "UP" : "DOWN");
}

void PlacePending(int cmd, double lots, double price, double sl, double tp, datetime expiry, string comment, color clr)
{
   if(!LiveTrading) { PrintFormat("WOULD place %s %.2f lots @ %.3f SL %.3f TP %.3f (LiveTrading is off)", comment, lots, price, sl, tp); return; }
   int ticket = OrderSend(Symbol(), cmd, lots, price, SlippagePoints, sl, tp, comment, MagicNumber, expiry, clr);
   if(ticket < 0)
   {
      int err = GetLastError();
      PrintFormat("%s failed with expiry (error %d), retrying without it", comment, err);
      ticket = OrderSend(Symbol(), cmd, lots, price, SlippagePoints, sl, tp, comment, MagicNumber, 0, clr);   // deleted at EndHour by ManagePendings
      if(ticket < 0) PrintFormat("%s failed: error %d", comment, GetLastError());
   }
}
//+------------------------------------------------------------------+
