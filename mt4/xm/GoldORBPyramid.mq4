//+------------------------------------------------------------------+
//|                                              GoldORBPyramid.mq4  |
//|  MOONSHOT build of GoldORB (user request Dec 17 2026): all-in    |
//|  entry, no fixed target; every StepR x stop-distance in profit   |
//|  it adds the largest size the floating profit allows and moves   |
//|  ALL stops to one stop-distance behind price. Snowballs on a     |
//|  trend, stopped out on a reversal. Holds HoldDays, trail 1.5x.   |
//|  UNTESTED as a strategy - a lottery ticket, sized to the $5.     |
//|                                                                  |
//|  US-session opening-range breakout for gold (XM GOLD#, M5)       |
//|                                                                  |
//|  Range  : M5 bars from 15:30 to 16:00 server time                |
//|           (= 8:30-9:00 New York, 9:30-10:00 PM Philippines)      |
//|  Entry  : first M5 close outside the range, at the next bar open |
//|  Stop   : middle of the range (+10 pts buffer)                   |
//|  Target : 2R.  Any open trade is closed at 19:00 server time.    |
//|  One trade per day, Monday-Friday.                               |
//|                                                                  |
//|  Research (Python, M1 data, 30-pt spread):                       |
//|    2026 Jan-Jun PF 1.24 | 2026 Jul-Nov PF 1.24 | 2025 PF 1.09     |
//|  Edge is small and NOT statistically proven. Demo-test first.    |
//+------------------------------------------------------------------+
#property strict
#property version "1.10"

input double   RiskPercent         = 100.0;    // Risk % of equity per trade
input double   MaxRiskPercent      = 100.0;   // Skip trade if the minimum lot would risk more than this
input double   RewardR             = 2.0;    // Take profit = this x stop distance
input int      RangeStartHour      = 15;     // Range start, server time (15:30 = 9:30 PM PHT)
input int      RangeStartMinute    = 30;
input int      RangeMinutes        = 30;     // Range length in minutes
input int      TradeUntilHour      = 19;     // No entries from here, and close open trade (19:00 = 1:00 AM PHT)
input bool     StopAtRangeMiddle   = true;   // true = stop at range middle; false = other side of range
input int      StopBufferPoints    = 10;     // Extra points beyond the stop reference
input int      MinStopPoints       = 100;    // Skip the day if stop < $1.00
input int      MaxStopPoints       = 4000;   // Skip the day if stop > $40.00
input int      MinRangePoints      = 100;    // Skip the day if range < $1.00
input int      MaxSpreadPoints     = 60;     // Skip entry if spread is wider
input int      MaxEntryDelaySec    = 60;     // Enter only in the first N seconds of the bar
input int      SlippagePoints      = 30;
input int      MagicNumber         = 880066;
input bool     Pyramid             = true;   // add on every StepR move, trail all stops
input double   StepR               = 1.0;    // add each time price moves this many stop-distances
input double   KeepPct             = 0.0;    // after an add, a stop-out still keeps this % of equity (0 = all-in)
input int      MaxAdds             = 20;
input double   TrailStops          = 1.5;    // stops sit this many stop-distances behind price
input int      HoldDays            = 2;      // close at TradeUntilHour this many days after entry (weekend -> Monday)
input double   AddFraction         = 0.5;    // each add uses this share of the size the profit allows (0.5 = half-size adds)

datetime lastBarTime  = 0;
datetime decidedDay   = 0;    // day on which the breakout was already acted on (traded or skipped)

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
input bool     SendDailySummary   = false;  // nightly + weekly summary (one EA per account)
input double   GoalBalance        = 100;  // shown in the summary as progress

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
   if(!SendHeartbeat || IsTesting()) return;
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
   if(Period() != PERIOD_M5)
      Print("Warning: GoldORB is designed for M5; current timeframe = ", Period());
   PrintFormat("%s specs: ContractSize=%.2f MinLot=%.2f LotStep=%.2f TickValue=%.5f TickSize=%.5f",
               Symbol(), MarketInfo(Symbol(), MODE_LOTSIZE), MarketInfo(Symbol(), MODE_MINLOT),
               MarketInfo(Symbol(), MODE_LOTSTEP), MarketInfo(Symbol(), MODE_TICKVALUE), MarketInfo(Symbol(), MODE_TICKSIZE));
   NotifyInit();
   return(INIT_SUCCEEDED);
}

datetime DayStart(datetime t) { return(t - (t % 86400)); }

//+------------------------------------------------------------------+
void OnTick()
{
   NTrades();
   NSummary();
   NHeartbeat();

   // Time exit for an open trade
   if(CountOpenTrades() > 0)
   {
      CloseAtSessionEnd();
      if(Pyramid && CountOpenTrades() > 0) ManagePyramid();
      return;
   }

   datetime barTime = Time[0];
   if(barTime == lastBarTime) return;
   lastBarTime = barTime;
   if(TimeCurrent() - barTime > MaxEntryDelaySec) return;

   int dow = TimeDayOfWeek(barTime);
   if(dow < 1 || dow > 5) return;

   datetime day        = DayStart(barTime);
   datetime rangeStart = day + RangeStartHour * 3600 + RangeStartMinute * 60;
   datetime rangeEnd   = rangeStart + RangeMinutes * 60;
   datetime tradeEnd   = day + TradeUntilHour * 3600;

   if(decidedDay == day) return;              // one decision per day
   if(barTime >= tradeEnd) return;
   if(Time[1] < rangeEnd) return;             // signal bar must close after the range

   // Build the range from M5 bars with open time in [rangeStart, rangeEnd)
   double hi = -1, lo = 1e12;
   int    n  = 0;
   for(int i = 1; i < 300 && Time[i] >= rangeStart; i++)
   {
      if(Time[i] < rangeEnd)
      {
         hi = MathMax(hi, High[i]);
         lo = MathMin(lo, Low[i]);
         n++;
      }
   }
   if(n < RangeMinutes / 5 - 1) return;
   if((hi - lo) < MinRangePoints * Point) { decidedDay = day; return; }

   // Was there an earlier close outside the range today? (then the first breakout was missed -> skip day)
   for(int j = 2; j < 300 && Time[j] >= rangeEnd; j++)
      if(Close[j] > hi || Close[j] < lo) { decidedDay = day; return; }

   int dir = 0;
   if(Close[1] > hi)      dir = 1;
   else if(Close[1] < lo) dir = -1;
   if(dir == 0) return;

   decidedDay = day;                          // first breakout of the day: act on it once
   for(int z = OrdersTotal() - 1; z >= 0; z--)
      if(OrderSelect(z, SELECT_BY_POS, MODE_TRADES) && OrderMagicNumber() != MagicNumber && OrderType() <= OP_SELL)
      { Print("Skip: another bot already has a trade open"); return; }

   if(MarketInfo(Symbol(), MODE_SPREAD) > MaxSpreadPoints)
   {
      Print("Skip: spread too wide at breakout");
      return;
   }

   double ref      = StopAtRangeMiddle ? (hi + lo) / 2.0 : (dir > 0 ? lo : hi);
   double stopDist = MathAbs(Bid - ref) + StopBufferPoints * Point;
   int    stopPts  = (int)MathRound(stopDist / Point);
   if(stopPts < MinStopPoints || stopPts > MaxStopPoints)
   {
      PrintFormat("Skip: stop %d pts outside %d..%d", stopPts, MinStopPoints, MaxStopPoints);
      return;
   }

   int baseStopPts = stopPts;
   if(Pyramid) stopPts = (int)MathRound(baseStopPts * TrailStops);
   double lots = CalculateLots(stopPts);
   if(lots <= 0) return;
   GlobalVariableSet("PYR_D_" + IntegerToString(MagicNumber), baseStopPts * Point);
   GlobalVariableSet("PYR_LAST_" + IntegerToString(MagicNumber), dir > 0 ? Ask : Bid);
   GlobalVariableSet("PYR_N_" + IntegerToString(MagicNumber), 0);

   ExecuteSplitOrder(dir > 0 ? OP_BUY : OP_SELL, lots, stopPts, dir > 0 ? "ORB Buy" : "ORB Sell",
                     dir > 0 ? clrDodgerBlue : clrCrimson);
}

//+------------------------------------------------------------------+
void CloseAtSessionEnd()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES)) continue;
      if(OrderSymbol() != Symbol() || OrderMagicNumber() != MagicNumber) continue;
      datetime tradeEnd = DayStart(OrderOpenTime()) + TradeUntilHour * 3600 + (Pyramid ? HoldDays * 86400 : 0);
      if(TimeDayOfWeek(tradeEnd) == 6) tradeEnd += 2 * 86400;      // Saturday -> Monday
      if(TimeDayOfWeek(tradeEnd) == 0) tradeEnd += 86400;
      if(TimeCurrent() < tradeEnd) continue;
      RefreshRates();
      double px = (OrderType() == OP_BUY) ? Bid : Ask;
      if(!OrderClose(OrderTicket(), OrderLots(), px, SlippagePoints, clrYellow))
         PrintFormat("Time-exit close failed #%d: error %d", OrderTicket(), GetLastError());
   }
}

//+------------------------------------------------------------------+
double CalculateLots(int slPoints)
{
   double equity       = AccountEquity();
   double tickValue    = MarketInfo(Symbol(), MODE_TICKVALUE);
   double tickSize     = MarketInfo(Symbol(), MODE_TICKSIZE);
   double lotStep      = MarketInfo(Symbol(), MODE_LOTSTEP);
   double minLot       = MarketInfo(Symbol(), MODE_MINLOT);
   double marginPerLot = MarketInfo(Symbol(), MODE_MARGINREQUIRED);
   if(equity <= 0 || tickValue <= 0 || tickSize <= 0 || lotStep <= 0 || marginPerLot <= 0) return(0);

   double lossPerLot = slPoints * tickValue * (Point / tickSize);
   double lots       = MathFloor((equity * RiskPercent / 100.0) / lossPerLot / lotStep + 1e-8) * lotStep;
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
void ExecuteSplitOrder(int cmd, double totalLots, int slPoints, string comment, color clr)
{
   double maxLot  = MarketInfo(Symbol(), MODE_MAXLOT);
   double minLot  = MarketInfo(Symbol(), MODE_MINLOT);
   double lotStep = MarketInfo(Symbol(), MODE_LOTSTEP);
   if(slPoints <= (int)MarketInfo(Symbol(), MODE_STOPLEVEL)) { Print("Skip: stop inside broker stop level"); return; }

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
         double sl = (cmd == OP_BUY) ? price - slPoints * Point : price + slPoints * Point;
         double tp = Pyramid ? 0 : ((cmd == OP_BUY) ? price + slPoints * RewardR * Point : price - slPoints * RewardR * Point);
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
int CountOpenTrades()
{
   int count = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber)
         count++;
   return(count);
}
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
// Pyramid: when price has moved StepR x d beyond the last entry, move every stop to
// (price - d) and add the largest size that keeps (equity at that stop) >= KeepPct% of equity.
void ManagePyramid()
{
   string m = IntegerToString(MagicNumber);
   if(!GlobalVariableCheck("PYR_D_" + m)) return;
   double d = GlobalVariableGet("PYR_D_" + m), last = GlobalVariableGet("PYR_LAST_" + m);
   int adds = (int)GlobalVariableGet("PYR_N_" + m);
   if(d <= 0 || adds >= MaxAdds) return;
   int dir = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber)
      { dir = (OrderType() == OP_BUY) ? 1 : -1; break; }
   if(dir == 0) return;
   RefreshRates();
   double px = (dir > 0) ? Bid : Ask;            // price we would close at
   if((px - last) * dir < StepR * d) return;
   if(MarketInfo(Symbol(), MODE_SPREAD) > MaxSpreadPoints) return;

   double newStop = NormalizeDouble(px - dir * TrailStops * d, Digits);
   double v = MarketInfo(Symbol(), MODE_TICKVALUE) / MarketInfo(Symbol(), MODE_TICKSIZE);   // $ per 1.0 price per lot
   // move all stops and compute equity if that stop is hit
   double eqAtStop = AccountBalance();
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES) || OrderSymbol() != Symbol() || OrderMagicNumber() != MagicNumber) continue;
      eqAtStop += OrderLots() * (newStop - OrderOpenPrice()) * dir * v + OrderSwap() + OrderCommission();
      if(MathAbs(OrderStopLoss() - newStop) >= Point && (newStop - OrderStopLoss()) * dir > 0)
         if(!OrderModify(OrderTicket(), OrderOpenPrice(), newStop, 0, 0, clrYellow))
            PrintFormat("Pyramid: stop move #%d failed: %d", OrderTicket(), GetLastError());
   }
   double entry = (dir > 0) ? Ask : Bid;
   double lossPerLot = MathAbs(entry - newStop) * v;
   double lotStep = MarketInfo(Symbol(), MODE_LOTSTEP), minLot = MarketInfo(Symbol(), MODE_MINLOT);
   double spendable = eqAtStop - AccountEquity() * KeepPct / 100.0;
   double lots = (lossPerLot > 0 && spendable > 0) ? MathFloor(spendable / lossPerLot / lotStep + 1e-8) * lotStep : 0;
   double maxByMargin = MathFloor((AccountFreeMargin() * 0.85) / MarketInfo(Symbol(), MODE_MARGINREQUIRED) / lotStep) * lotStep;
   lots = MathFloor(lots * AddFraction / lotStep + 1e-8) * lotStep;
   if(lots > maxByMargin) lots = maxByMargin;
   GlobalVariableSet("PYR_LAST_" + m, px);
   GlobalVariableSet("PYR_N_" + m, adds + 1);
   PrintFormat("Pyramid step %d: price %.2f, all stops -> %.2f (equity there %.2f), add %.2f lots", adds + 1, px, newStop, eqAtStop, lots);
   if(lots < minLot) return;
   lots = NormalizeDouble(lots, 2);
   int ticket = OrderSend(Symbol(), dir > 0 ? OP_BUY : OP_SELL, lots, NormalizeDouble(entry, Digits), SlippagePoints,
                          newStop, 0, "ORB pyramid " + IntegerToString(adds + 1), MagicNumber, 0, dir > 0 ? clrDodgerBlue : clrCrimson);
   if(ticket < 0) PrintFormat("Pyramid add failed: %d", GetLastError());
}
//+------------------------------------------------------------------+
