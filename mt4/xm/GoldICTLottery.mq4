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
input double StakeUSD     = 2.65;    // Dollars risked per shot (0 = use StakePct instead)
input int    MaxShots     = 2;       // Bullets: stop for good after this many trades (0 = no limit)
input double StakePct     = 20.0;    // Risk per trade, % of equity (only if StakeUSD = 0)
input double MaxStakePct  = 35.0;    // Skip if the smallest lot risks more than this %
input double RewardR      = 3.0;     // Target = this x risk
input double TargetEquity = 95.0;    // Stop opening trades at this equity (FTMO fee)
input double MinStopSpreads = 5.0;   // Skip gaps whose stop is under this many spreads
input int    MaxSpreadPts = 60;
input int    Magic        = 990077;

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
