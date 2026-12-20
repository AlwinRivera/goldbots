//+------------------------------------------------------------------+
//|                                          GoldWeeklyPyramid.mq4   |
//|  XM GOLDm#. One all-in shot per week:                            |
//|   - from Monday, first M15 close beyond LAST WEEK's high/low     |
//|   - d = last week's range / 4; first stop TrailStops x d away    |
//|   - every d in profit: half-size add, all stops trail 1.5 x d    |
//|   - everything closes Friday at FridayCloseHour (server)         |
//|   - one entry per week; skips if another bot has a trade open    |
//|  Research: research/scalp/week.py (Dec 17 2026), 191 weeks       |
//|  2023-26, fresh $5/week: bust 13%, avg Friday $6.56, best $177.  |
//|  Lottery-sized: XM only.                                         |
//+------------------------------------------------------------------+
#property strict
#property version "1.00"

input double   RiskPercent         = 100.0;  // first entry risks this % of equity at its stop
input double   MaxRiskPercent      = 100.0;  // skip if the minimum lot would risk more than this %
input double   RangeDivisor        = 4.0;    // d = last week's range / this
input double   StepR               = 1.0;    // add each time price moves this many d
input double   TrailStops          = 1.5;    // stops sit this many d behind price
input double   AddFraction         = 0.5;    // each add = this share of what the profit allows
input int      MaxAdds             = 20;
input int      FridayCloseHour     = 22;     // server hour on Friday to close everything (22 = 4 AM Sat PHT)
input int      MinStopPoints       = 100;
input int      MaxSpreadPoints     = 60;
input int      SlippagePoints      = 30;
input int      MagicNumber         = 770077;
input double   KeepPct             = 0.0;
input double   TargetEquity        = 100.0;  // FTMO fund: at/above this, no new entries (withdraw for the challenge)

datetime lastBarTime = 0;
datetime decidedWeek = 0;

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
   PrintFormat("GoldWeekly inputs: Risk=%.0f%% d=range/%.1f step=%.1f trail=%.1f adds=%.2f FriClose=%d Magic=%d", RiskPercent, RangeDivisor, StepR, TrailStops, AddFraction, FridayCloseHour, MagicNumber);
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

   if(CountOpenTrades() > 0)
   {
      CloseAtWeekEnd();
      if(CountOpenTrades() > 0) ManagePyramid();
      return;
   }
   datetime now = TimeCurrent();
   int dow = TimeDayOfWeek(now);
   if(dow < 1 || dow > 5) return;
   if(dow == 5 && TimeHour(now) >= FridayCloseHour - 1) return;     // no new entries in the last hour of the week
   datetime wk = iTime(NULL, PERIOD_W1, 0);
   if(wk <= 0 || decidedWeek == wk) return;
   datetime m15 = iTime(NULL, PERIOD_M15, 0);
   if(m15 == lastBarTime) return;                // act once per new M15 bar
   lastBarTime = m15;
   double hi = iHigh(NULL, PERIOD_W1, 1), lo = iLow(NULL, PERIOD_W1, 1);
   if(hi <= 0 || lo <= 0 || hi <= lo) return;
   double d = (hi - lo) / RangeDivisor;
   // earlier M15 close this week beyond the range? then the first breakout was missed -> skip the week
   double c1 = iClose(NULL, PERIOD_M15, 1);
   for(int j = 2; j < 600 && iTime(NULL, PERIOD_M15, j) >= wk; j++)
   {
      double cj = iClose(NULL, PERIOD_M15, j);
      if(cj > hi || cj < lo) { decidedWeek = wk; PrintFormat("Weekly: first breakout already happened this week -> skip"); return; }
   }
   if(iTime(NULL, PERIOD_M15, 1) < wk) return;
   int dir = 0;
   if(c1 > hi) dir = 1; else if(c1 < lo) dir = -1;
   if(dir == 0) return;
   decidedWeek = wk;
   if(AccountEquity() >= TargetEquity) { PrintFormat("Weekly: equity %.2f >= target %.2f -> no new shot. Withdraw for FTMO.", AccountEquity(), TargetEquity); return; }
   for(int z = OrdersTotal() - 1; z >= 0; z--)
      if(OrderSelect(z, SELECT_BY_POS, MODE_TRADES) && OrderMagicNumber() != MagicNumber && OrderType() <= OP_SELL)
      { Print("Weekly: skip, another bot already has a trade open"); return; }
   if(MarketInfo(Symbol(), MODE_SPREAD) > MaxSpreadPoints) { decidedWeek = 0; return; }   // retry next bar
   int basePts = (int)MathRound(d / Point);
   int stopPts = (int)MathRound(basePts * TrailStops);
   if(basePts < MinStopPoints) { PrintFormat("Weekly: d %d pts too small -> skip", basePts); return; }
   double lots = CalculateLots(stopPts);
   if(lots <= 0) return;
   GlobalVariableSet("PYR_D_" + IntegerToString(MagicNumber), basePts * Point);
   GlobalVariableSet("PYR_LAST_" + IntegerToString(MagicNumber), dir > 0 ? Ask : Bid);
   GlobalVariableSet("PYR_N_" + IntegerToString(MagicNumber), 0);
   PrintFormat("Weekly: last week %.2f-%.2f, d=%.2f, break %s at %.2f", lo, hi, d, dir > 0 ? "UP" : "DOWN", c1);
   ExecuteSplitOrder(dir > 0 ? OP_BUY : OP_SELL, lots, stopPts, dir > 0 ? "Weekly Buy" : "Weekly Sell", dir > 0 ? clrDodgerBlue : clrCrimson);
}

//+------------------------------------------------------------------+
void CloseAtWeekEnd()
{
   datetime now = TimeCurrent();
   bool weekEnd = (TimeDayOfWeek(now) == 5 && TimeHour(now) >= FridayCloseHour);
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES)) continue;
      if(OrderSymbol() != Symbol() || OrderMagicNumber() != MagicNumber) continue;
      bool stale = (iTime(NULL, PERIOD_W1, 0) > OrderOpenTime() + 3 * 86400 && TimeDayOfWeek(now) >= 1);  // left over from last week (e.g. MT4 was off Friday)
      if(!weekEnd && !stale) continue;
      RefreshRates();
      double px = (OrderType() == OP_BUY) ? Bid : Ask;
      if(!OrderClose(OrderTicket(), OrderLots(), px, SlippagePoints, clrYellow))
         PrintFormat("Week-end close failed #%d: error %d", OrderTicket(), GetLastError());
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
         double tp = 0;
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
