//+------------------------------------------------------------------+
//| GoldICTLottery.mq4 - ICT Silver Bullet on gold, played as a      |
//| LOTTERY with money the user accepts losing. NOT a proven edge    |
//| (research Round 31: 232 trades 2023-26, best of 30 versions).    |
//| Chart: GOLDm#, M5. Server time = New York + 7h.                  |
//| 17:00-18:00 server (23:00-24:00 PHT): after price swept ONLY the |
//| London high (10:00-16:29) take bearish gaps, ONLY the low take   |
//| bullish gaps. Limit at the gap middle, stop behind the gap,      |
//| RewardR target, close at 23:00 server. One trade a day.          |
//+------------------------------------------------------------------+
#property strict
input bool   LiveTrading  = false;   // SAFETY: false = only log what it would do. YOU switch this to true.
input double StakeUSD     = 0.0;    // Dollars risked per shot (0 = use StakePct instead)
input int    MaxShots     = 0;       // Bullets: stop for good after this many trades (0 = no limit)
input double StakePct     = 50.0;    // Risk per trade, % of equity (only if StakeUSD = 0)
input double MaxStakePct  = 60.0;    // Skip if the smallest lot risks more than this %
input double RewardR      = 3.0;     // Target = this x risk
input double TargetEquity = 100000.0;    // Stop opening trades at this equity (FTMO fee)
input double MinStopSpreads = 5.0;   // Skip gaps whose stop is under this many spreads
input int    MaxSpreadPts = 60;
input int    Magic        = 990077;

// --- GoldNotify (copied from GoldBoldBreakout): online signal, trade alerts, nightly summary ---
input string   _notify_           = "---- Telegram alerts ----";
input bool     UseNotify          = true;   // Telegram trade alerts
input bool     SendHeartbeat      = true;   // MT4-alive signal for the offline alarm
input bool     SendDailySummary   = true;   // nightly + weekly summary (one EA per account)
input double   GoalBalance        = 100000;     // shown in the summary as progress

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
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == Magic)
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
   if(!SendHeartbeat || IsTesting() || StringFind(Symbol(), "GOLD") != 0) return;   // one heartbeat per account: the gold chart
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
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES) || OrderSymbol() != Symbol() || OrderMagicNumber() != Magic) continue;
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
   if(!SendDailySummary || IsTesting() || StringFind(Symbol(), "GOLD") != 0) return;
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
// --- end GoldNotify ---

datetime lastBar = 0, doneDay = 0;
string GV(string k) { return("GICT" + IntegerToString(Magic) + "_" + k); }
// Shots fired: remembered on this PC (reset: F3 in MT4, delete GICT..._shots and _last)
void NoteShot(int tk) { if(tk > GlobalVariableGet(GV("last"))) { GlobalVariableSet(GV("last"), tk); GlobalVariableSet(GV("shots"), GlobalVariableGet(GV("shots")) + 1); GlobalVariablesFlush(); PrintFormat("shot %.0f fired, ticket %d", GlobalVariableGet(GV("shots")), tk); } }
void ScanShots()
{
   int seen[]; int n = 0;
   for(int pass = 0; pass < 2; pass++)
      for(int i = 0; i < (pass ? OrdersTotal() : OrdersHistoryTotal()); i++)
         if(OrderSelect(i, SELECT_BY_POS, pass ? MODE_TRADES : MODE_HISTORY) && OrderSymbol() == Symbol() && OrderMagicNumber() == Magic && OrderType() <= OP_SELL)
         { ArrayResize(seen, n + 1); seen[n++] = OrderTicket(); }
   if(n > 1) ArraySort(seen);
   for(int j = 0; j < n; j++) NoteShot(seen[j]);
}

int OnInit()
{
   ScanShots();
   PrintFormat("GoldICT shots used %.0f of %d, stake $%.2f per shot, margin for 1 lot $%.2f", GlobalVariableGet(GV("shots")), MaxShots, StakeUSD, MarketInfo(Symbol(), MODE_MARGINREQUIRED));
   PrintFormat("GoldICT inputs: Live=%s Stake=%.0f%% MaxStake=%.0f%% R=%.1f Target=%.2f Magic=%d minLot=%.2f step=%.2f", LiveTrading ? "YES" : "no (log only)",
      StakePct, MaxStakePct, RewardR, TargetEquity, Magic, MarketInfo(Symbol(), MODE_MINLOT), MarketInfo(Symbol(), MODE_LOTSTEP));
   if(Period() != PERIOD_M5) { Alert("GoldICTLottery needs an M5 chart"); return(INIT_FAILED); }
   if(StringFind(Symbol(), "GOLD") != 0) { Alert("GoldICTLottery is for gold only"); return(INIT_FAILED); }
   NotifyInit();
   NHeartbeat();
   return(INIT_SUCCEEDED);
}
int Count(bool pend)
{
   int k = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == Magic && (OrderType() > OP_SELL) == pend) k++;
   return(k);
}
bool TradedToday(datetime day)
{
   for(int i = OrdersHistoryTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_HISTORY) && OrderSymbol() == Symbol() && OrderMagicNumber() == Magic && OrderType() <= OP_SELL && OrderOpenTime() >= day) return(true);
   return(false);
}
void DropPendings()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == Magic && OrderType() > OP_SELL)
         if(!OrderDelete(OrderTicket())) PrintFormat("delete failed %d", GetLastError());
}
void CloseLate(datetime now)
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES) || OrderSymbol() != Symbol() || OrderMagicNumber() != Magic || OrderType() > OP_SELL) continue;
      datetime d0 = OrderOpenTime() - OrderOpenTime() % 86400;
      if(now < d0 + 23 * 3600) continue;
      RefreshRates();
      if(!OrderClose(OrderTicket(), OrderLots(), OrderType() == OP_BUY ? Bid : Ask, 50)) PrintFormat("close failed %d", GetLastError());
   }
}
double Lots(double risk)
{
   double tv = MarketInfo(Symbol(), MODE_TICKVALUE), ts = MarketInfo(Symbol(), MODE_TICKSIZE), st = MarketInfo(Symbol(), MODE_LOTSTEP), mn = MarketInfo(Symbol(), MODE_MINLOT);
   if(tv <= 0 || ts <= 0 || st <= 0) return(0);
   double perLot = risk / ts * tv, eq = AccountEquity(), mr = MarketInfo(Symbol(), MODE_MARGINREQUIRED);
   if(mr <= 0) return(0);
   double cap = StakeUSD > 0 ? MathMin(StakeUSD * 1.2, eq) : eq * MaxStakePct / 100;
   double lots = MathFloor((StakeUSD > 0 ? MathMin(StakeUSD, eq * 0.95) : eq * StakePct / 100) / perLot / st + 1e-9) * st;
   double room = MathFloor(AccountFreeMargin() * 0.8 / mr / st) * st;      // leave margin so the broker does not close it early
   if(lots > room) { PrintFormat("size cut from %.2f to %.2f lots by margin", lots, room); lots = room; }
   if(room < mn) { Print("skip: not enough margin"); return(0); }
   if(lots < mn) { lots = mn; if(mn * perLot > cap) { PrintFormat("skip: smallest lot risks $%.2f of $%.2f", mn * perLot, eq); return(0); } }
   return(NormalizeDouble(MathMin(lots, MarketInfo(Symbol(), MODE_MAXLOT)), 2));
}
void OnTick()
{
   datetime now = TimeCurrent(), day = now - now % 86400;
   int m = (int)((now - day) / 60);
   CloseLate(now);
   static int lastTot = -1, lastHist = -1;
   if(OrdersTotal() != lastTot || OrdersHistoryTotal() != lastHist) { lastTot = OrdersTotal(); lastHist = OrdersHistoryTotal(); ScanShots(); }
   if(Count(false) > 0) { if(Count(true) > 0) DropPendings(); doneDay = day; return; }
   if(m < 1020 || m >= 1080) { if(Count(true) > 0) DropPendings(); return; }
   if(Time[0] == lastBar) return;
   lastBar = Time[0];
   int dow = TimeDayOfWeek(now);
   if(MaxShots > 0 && GlobalVariableGet(GV("shots")) >= MaxShots) { if(Count(true) > 0) DropPendings(); static bool told = false; if(!told) { told = true; Alert("GoldICT: all shots used, bot is finished"); } return; }
   if(dow < 1 || dow > 5 || doneDay == day || AccountEquity() >= TargetEquity || TradedToday(day)) return;
   if(Time[3] < day + 17 * 3600) return;                              // all three gap bars inside the window
   int side = 0;
   if(Low[1] > High[3]) side = 1; else if(High[1] < Low[3]) side = -1;
   if(!side) return;
   double LH = 0, LL = 1e9, NH = 0, NL = 1e9; int n = 0;
   for(int i = 1; i < 200 && Time[i] >= day + 10 * 3600; i++)
   {
      if(Time[i] < day + 16 * 3600 + 1800) { LH = MathMax(LH, High[i]); LL = MathMin(LL, Low[i]); n++; }
      else { NH = MathMax(NH, High[i]); NL = MathMin(NL, Low[i]); }
   }
   if(n < 60) { Print("skip: London bars missing"); return; }
   bool up = NH > LH, dn = NL < LL;
   if(up == dn || (side == 1 && !dn) || (side == -1 && !up)) { PrintFormat("gap %d ignored: swept high=%d low=%d", side, up, dn); return; }
   double e = side == 1 ? (Low[1] + High[3]) / 2 : (High[1] + Low[3]) / 2;
   double sl = side == 1 ? MathMin(Low[3], Low[2]) : MathMax(High[3], High[2]);
   double risk = (e - sl) * side; RefreshRates(); double sp = Ask - Bid;
   if(sp / Point > MaxSpreadPts || risk < MinStopSpreads * sp) { PrintFormat("skip: stop %.2f too small for spread %.2f", risk, sp); return; }
   double lots = Lots(risk + sp); if(lots <= 0) return;
   // charts show the bid: shift the ask-side prices by the spread so fills match the test
   double px = NormalizeDouble(side == 1 ? e + sp : e, Digits), s = NormalizeDouble(side == 1 ? sl : sl + sp, Digits), t = NormalizeDouble(side == 1 ? e + RewardR * risk : e - RewardR * risk + sp, Digits);
   PrintFormat("%s %s limit %.2f lots @ %.2f SL %.2f TP %.2f, risk about $%.2f of $%.2f", LiveTrading ? "ORDER" : "WOULD", side == 1 ? "buy" : "sell", lots, px, s, t,
      lots * (risk + sp) / MarketInfo(Symbol(), MODE_TICKSIZE) * MarketInfo(Symbol(), MODE_TICKVALUE), AccountEquity());
   if(!LiveTrading) return;
   int op = side == 1 ? OP_BUYLIMIT : OP_SELLLIMIT;
   if(OrderSend(Symbol(), op, lots, px, 30, s, t, "ICT", Magic, day + 18 * 3600, clrGold) < 0)
   {
      int er = GetLastError();
      if(er != 147 || OrderSend(Symbol(), op, lots, px, 30, s, t, "ICT", Magic, 0, clrGold) < 0) PrintFormat("order failed %d", er);
   }
}
