//+------------------------------------------------------------------+
//| SessionFireworks.mq4 - intraday session breakouts, 3 yen pairs   |
//| from ONE chart. A GAMBLE the user chose knowingly (Round 45):    |
//| no proven edge after spread; most likely the balance runs out.   |
//|  Round 0: range 02:00-10:00 server (8 AM-4 PM PHT), orders live  |
//|           10:00-16:30 (4-10:30 PM PHT)                           |
//|  Round 1: range 10:00-16:30 server, orders live 16:30-23:00      |
//|           (10:30 PM-5 AM PHT)                                    |
//| Buy stop at the high, sell stop at the low, stop other side, 2R. |
//| Attach to ONE EURJPYm# chart (any timeframe).                    |
//+------------------------------------------------------------------+
#property strict
#property version "1.00"

input bool     LiveTrading     = false;  // SAFETY: false = only log. YOU switch this to true.
input double   RiskPct         = 5.0;    // Risk per trade, % of equity (compounds). The smallest lot may force a bit more
input double   MaxTradeRiskPct = 15.0;   // Skip if the smallest lot would risk more than this %
input double   MaxTotalRiskPct = 60.0;   // No new orders if all open trades on the account could lose more than this %
input double   GoalBalance     = 95.0;   // At/above this equity: no new trades
input double   RewardR         = 2.0;    // Take profit = this x stop distance
input int      MaxSpreadPoints = 45;     // Wait while spread is wider than this
input int      MaxHoldDays     = 5;      // Close trades older than this
input int      MagicBase       = 660051; // +0 = Asia round, +1 = London round
input bool     UseNotify       = true;   // Telegram trade alerts

string   PAIRS[3] = {"EURJPYm#", "GBPJPYm#", "AUDJPYm#"};
int      R0[2] = {120, 600}, R1[2] = {600, 990}, O1[2] = {990, 1380};   // range start, range end = orders start, orders end (server minutes)
datetime decided[3][2];
string   lastWhy[3];
string   gTgToken = "", gTgChat = "", gAcct = "";
int      gKnown[];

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
   EventSetTimer(10);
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


int OnInit()
{
   if(StringFind(Symbol(), "EURJPYm") != 0) { Alert("SessionFireworks: attach it to one EURJPYm# chart only"); return(INIT_FAILED); }
   if(!IsDemo() && StringFind(AccountCompany(), "XM") < 0) { Alert("SessionFireworks is for the XM account only"); return(INIT_FAILED); }
   ArrayInitialize(decided, 0);
   for(int i = 0; i < 3; i++) { lastWhy[i] = ""; SymbolSelect(PAIRS[i], true); iTime(PAIRS[i], PERIOD_M5, 0); }
   NotifyInit();
   for(int k = OrdersTotal() - 1; k >= 0; k--)
      if(OrderSelect(k, SELECT_BY_POS, MODE_TRADES) && Mine() && OrderType() <= OP_SELL) { int n = ArraySize(gKnown); ArrayResize(gKnown, n + 1); gKnown[n] = OrderTicket(); }
   PrintFormat("SessionFireworks started: Live=%s Risk=%.1f%% MaxTrade=%.0f%% MaxTotal=%.0f%% Goal=%.2f R=%.1f Magic=%d", LiveTrading ? "YES" : "no (log only)", RiskPct, MaxTradeRiskPct, MaxTotalRiskPct, GoalBalance, RewardR, MagicBase);
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTick()  { Work(); }
void OnTimer() { Work(); }

bool Mine() { return(OrderMagicNumber() == MagicBase || OrderMagicNumber() == MagicBase + 1); }

void Why(int p, string w) { if(w != lastWhy[p]) { lastWhy[p] = w; Print(PAIRS[p], ": ", w); } }

double PerPrice(string s)   // account money per 1.0 price move per lot
{
   double ts = MarketInfo(s, MODE_TICKSIZE);
   return(ts > 0 ? MarketInfo(s, MODE_TICKVALUE) / ts : 0);
}

double OpenRisk()   // what all open trades on the account would lose from here if every stop is hit
{
   double r = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderType() <= OP_SELL)
      {
         if(OrderStopLoss() <= 0) { r += AccountEquity(); continue; }
         double d = OrderType() == OP_BUY ? OrderClosePrice() - OrderStopLoss() : OrderStopLoss() - OrderClosePrice();
         r += MathMax(d, 0) * OrderLots() * PerPrice(OrderSymbol());
      }
   return(r);
}

bool Used(string s, int magic, datetime day)   // this pair and round already had orders today (survives restarts)
{
   for(int pass = 0; pass < 2; pass++)
      for(int i = (pass ? OrdersTotal() : OrdersHistoryTotal()) - 1; i >= 0; i--)
         if(OrderSelect(i, SELECT_BY_POS, pass ? MODE_TRADES : MODE_HISTORY) && OrderSymbol() == s && OrderMagicNumber() == magic && OrderOpenTime() >= day) return(true);
   return(false);
}

void Work()
{
   static bool inWork = false;
   if(inWork) return;
   inWork = true;
   Trades();
   datetime now = TimeCurrent(), day = now - (now % 86400);
   int m = (int)((now % 86400) / 60), dow = TimeDayOfWeek(now);
   if(IsConnected() && dow >= 1 && dow <= 5)
      for(int k = 0; k < 2; k++)
         if(m >= R1[k] && m < O1[k] - 15)
            for(int p = 0; p < 3; p++) if(decided[p][k] != day) Setup(p, k, day);
   inWork = false;
}

void Setup(int p, int k, datetime day)
{
   string s = PAIRS[p];
   int magic = MagicBase + k;
   if(LiveTrading && (!IsTradeAllowed() || !IsExpertEnabled())) { Why(p, "AutoTrading is off or busy"); return; }
   if(Used(s, magic, day)) { decided[p][k] = day; return; }
   if(AccountEquity() >= GoalBalance) { Why(p, "goal reached, no new trades"); return; }

   // range of this round, and what price did since it ended
   datetime t0 = day + R0[k] * 60, t1 = day + R1[k] * 60;
   datetime bar0 = iTime(s, PERIOD_M5, 0);
   if(bar0 < TimeCurrent() - 900) { Why(p, "loading 5-minute history"); return; }
   double hi = 0, lo = 1e9, hi2 = 0, lo2 = 1e9; int n = 0;
   for(int i = 0; i < 400; i++)
   {
      datetime t = iTime(s, PERIOD_M5, i);
      if(t <= 0 || t < t0) break;
      double h = iHigh(s, PERIOD_M5, i), l = iLow(s, PERIOD_M5, i);
      if(t >= t1) { hi2 = MathMax(hi2, h); lo2 = MathMin(lo2, l); }
      else { hi = MathMax(hi, h); lo = MathMin(lo, l); n++; }
   }
   if(n < (R1[k] - R0[k]) / 5 * 8 / 10) { Why(p, StringFormat("waiting for history (%d bars)", n)); return; }
   RefreshRates();
   double bid = MarketInfo(s, MODE_BID), ask = MarketInfo(s, MODE_ASK), pt = MarketInfo(s, MODE_POINT), sp = ask - bid;
   int dg = (int)MarketInfo(s, MODE_DIGITS);
   if(bid <= 0 || pt <= 0) return;
   string rn = k == 0 ? "Asia round" : "London round";
   if(hi2 >= hi || lo2 <= lo || bid >= hi || bid <= lo) { decided[p][k] = day; Why(p, rn + ": range already broken, skipped"); return; }
   if(sp > MaxSpreadPoints * pt) { Why(p, "spread too wide, waiting"); return; }

   double be = NormalizeDouble(hi + sp, dg), bs = NormalizeDouble(lo, dg), ss = NormalizeDouble(hi + sp, dg), se = NormalizeDouble(lo, dg), R = hi - lo;
   double bt = NormalizeDouble(hi + RewardR * R, dg), st = NormalizeDouble(lo - RewardR * R, dg);
   double lvl = MarketInfo(s, MODE_STOPLEVEL) * pt;
   if(be - ask <= lvl || bid - se <= lvl) { Why(p, "price at the edge of the range, waiting"); return; }

   double eq = AccountEquity(), per1 = (be - bs) * PerPrice(s), minL = MarketInfo(s, MODE_MINLOT), step = MarketInfo(s, MODE_LOTSTEP);
   if(eq <= 0 || per1 <= 0 || minL <= 0 || step <= 0) return;
   double lots = MathFloor(eq * RiskPct / 100.0 / per1 / step + 1e-6) * step;
   lots = NormalizeDouble(MathMin(MathMax(lots, minL), MarketInfo(s, MODE_MAXLOT)), 2);
   double risk = lots * per1;
   if(risk > eq * MaxTradeRiskPct / 100.0) { decided[p][k] = day; Why(p, StringFormat("%s: smallest trade risks $%.2f (%.0f%%), skipped", rn, risk, 100 * risk / eq)); return; }
   if(OpenRisk() + risk > eq * MaxTotalRiskPct / 100.0) { Why(p, "too much already at risk, waiting"); return; }

   decided[p][k] = day;
   datetime expiry = day + O1[k] * 60;
   PrintFormat("%s %s: range %.3f-%.3f, %.2f lots, risk $%.2f (%.1f%%), spread %.1f pips", s, rn, lo, hi, lots, risk, 100 * risk / eq, sp / pt / 10);
   Place(s, OP_BUYSTOP, lots, be, bs, bt, magic, expiry, dg, rn);
   Place(s, OP_SELLSTOP, lots, se, ss, st, magic, expiry, dg, rn);
}

void Place(string s, int cmd, double lots, double price, double sl, double tp, int magic, datetime expiry, int dg, string rn)
{
   string side = cmd == OP_BUYSTOP ? "BuyStop" : "SellStop";
   if(!LiveTrading) { PrintFormat("WOULD place %s %s %.2f lots @ %.3f SL %.3f TP %.3f (LiveTrading is off)", s, side, lots, price, sl, tp); return; }
   ResetLastError();
   int t = OrderSend(s, cmd, lots, price, 30, sl, tp, "Fireworks " + rn, magic, expiry, cmd == OP_BUYSTOP ? clrDodgerBlue : clrCrimson);
   if(t < 0) PrintFormat("%s %s failed: error %d", s, side, GetLastError());
   else PrintFormat("PLACED %s %s #%d %.2f lots @ %.3f SL %.3f TP %.3f", s, side, t, lots, price, sl, tp);
}

// announce opened/closed trades, close old ones
void Trades()
{
   int cur[]; ArrayResize(cur, 0);
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES) || !Mine() || OrderType() > OP_SELL) continue;
      int t = OrderTicket();
      if(LiveTrading && TimeCurrent() - OrderOpenTime() > MaxHoldDays * 86400 && IsTradeAllowed())
         if(!OrderClose(t, OrderLots(), OrderClosePrice(), 30, clrOrange)) PrintFormat("time close failed #%d: error %d", t, GetLastError());
      if(!OrderSelect(t, SELECT_BY_TICKET) || OrderCloseTime() > 0) continue;
      int n = ArraySize(cur); ArrayResize(cur, n + 1); cur[n] = t;
      bool known = false;
      for(int k = 0; k < ArraySize(gKnown); k++) if(gKnown[k] == t) known = true;
      if(known) continue;
      double r = OrderLots() * MathAbs(OrderOpenPrice() - OrderStopLoss()) * PerPrice(OrderSymbol());
      TgSend("Fireworks opened " + (OrderType() == OP_BUY ? "BUY " : "SELL ") + DoubleToString(OrderLots(), 2) + " " + OrderSymbol() + " @ " + DoubleToString(OrderOpenPrice(), 3) +
             "\nSL " + DoubleToString(OrderStopLoss(), 3) + " - TP " + DoubleToString(OrderTakeProfit(), 3) + "\nRisk $" + DoubleToString(r, 2));
   }
   for(int j = 0; j < ArraySize(gKnown); j++)
   {
      bool still = false;
      for(int q = 0; q < ArraySize(cur); q++) if(cur[q] == gKnown[j]) still = true;
      if(still || !OrderSelect(gKnown[j], SELECT_BY_TICKET, MODE_HISTORY) || OrderCloseTime() == 0) continue;
      double pl = OrderProfit() + OrderSwap() + OrderCommission();
      TgSend("Fireworks " + (pl >= 0 ? "WIN +$" : "LOSS -$") + DoubleToString(MathAbs(pl), 2) + " " + OrderSymbol() + "\nBalance: $" + DoubleToString(AccountBalance(), 2));
   }
   ArrayResize(gKnown, ArraySize(cur));
   for(int z = 0; z < ArraySize(cur); z++) gKnown[z] = cur[z];
}
//+------------------------------------------------------------------+
