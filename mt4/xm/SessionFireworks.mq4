//+------------------------------------------------------------------+
//| SessionFireworks.mq4 - non-stop breakouts on 3 yen pairs from    |
//| ONE chart. A GAMBLE the user chose knowingly (Round 46): no      |
//| proven edge after spread; most likely the balance runs out.      |
//| Every hour, per pair: buy stop at the 8-hour high, sell stop at  |
//| the 8-hour low, stop at the other side, 2R target. No daily      |
//| trade limit; only the money at risk is capped.                   |
//| New orders 02:00-22:00 server (8 AM-4 AM PHT), Mon-Fri.          |
//| Attach to ONE EURJPYm# chart (any timeframe).                    |
//+------------------------------------------------------------------+
#property strict
#property version "2.01"

input bool     LiveTrading     = false;  // SAFETY: false = only log. YOU switch this to true.
input double   RiskPct         = 5.0;    // Risk per trade, % of equity (compounds). The smallest lot may force a bit more
input double   MaxTradeRiskPct = 15.0;   // Skip if the smallest lot would risk more than this %
input double   MaxTotalRiskPct = 60.0;   // No new orders if all open trades on the account could lose more than this %
input double   GoalBalance     = 95.0;   // At/above this equity: no new trades
input double   RewardR         = 2.0;    // Take profit = this x stop distance
input int      MaxSpreadPoints = 45;     // Wait while spread is wider than this
input int      MaxHoldDays     = 5;      // Close trades older than this
input int      RangeBars       = 96;     // Range = last 96 five-minute bars (8 hours)
input int      ReloadMinutes   = 60;     // New setup per pair this often
input int      MagicBase       = 660051;
input bool     UseNotify       = true;   // Telegram trade alerts

string   PAIRS[3] = {"EURJPYm#", "GBPJPYm#", "AUDJPYm#"};
datetime lastDraw[3];                    // log-only mode: when this pair last had a setup
string   lastWhy[3];
datetime readyAt[3];                     // history looked complete; use it from this time on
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
   ArrayInitialize(lastDraw, 0); ArrayInitialize(readyAt, 0);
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

bool Mine() { return(OrderMagicNumber() == MagicBase); }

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

// state of one pair: is an order still waiting, and when was the last fill? Deletes the leftover side once one side filled.
void PairState(string s, bool &waiting, datetime &lastFill)
{
   waiting = false; lastFill = 0;
   for(int pass = 0; pass < 2; pass++)
   {
      int total = pass ? OrdersTotal() : OrdersHistoryTotal();
      for(int i = total - 1; i >= 0; i--)
         if(OrderSelect(i, SELECT_BY_POS, pass ? MODE_TRADES : MODE_HISTORY) && OrderSymbol() == s && Mine() && OrderType() <= OP_SELL && OrderOpenTime() > lastFill) lastFill = OrderOpenTime();
   }
   for(int k = OrdersTotal() - 1; k >= 0; k--)
   {
      if(!OrderSelect(k, SELECT_BY_POS, MODE_TRADES) || OrderSymbol() != s || !Mine() || OrderType() <= OP_SELL) continue;
      if(lastFill >= OrderOpenTime() && LiveTrading && IsTradeAllowed())
      {
         int t = OrderTicket();
         if(OrderDelete(t)) { PrintFormat("%s: other side filled, removed #%d", s, t); continue; }
         PrintFormat("%s: could not remove #%d, error %d", s, t, GetLastError());
      }
      waiting = true;
   }
}

void Work()
{
   static bool inWork = false;
   if(inWork) return;
   inWork = true;
   Trades();
   datetime now = TimeCurrent();
   int dow = TimeDayOfWeek(now), hr = TimeHour(now);
   for(int p = 0; p < 3 && IsConnected(); p++)
   {
      bool waiting; datetime fill;
      PairState(PAIRS[p], waiting, fill);
      if(waiting || dow < 1 || dow > 5 || hr < 2 || hr >= 22) continue;
      if(now - MathMax(fill, lastDraw[p]) < ReloadMinutes * 60) continue;
      Setup(p);
   }
   inWork = false;
}

void Setup(int p)
{
   string s = PAIRS[p];
   if(LiveTrading && (!IsTradeAllowed() || !IsExpertEnabled())) { Why(p, "AutoTrading is off or busy"); return; }
   if(AccountEquity() >= GoalBalance) { Why(p, "goal reached, no new trades"); return; }
   datetime b0 = iTime(s, PERIOD_M5, 0), bN = iTime(s, PERIOD_M5, RangeBars);
   bool afterWeekend = TimeDayOfWeek(TimeCurrent()) == 1 && TimeHour(TimeCurrent()) < 12;
   int span = afterWeekend ? 4 * 86400 : RangeBars * 300 + 3 * 3600;   // missing bars make the window too long -> history has a hole
   if(b0 < TimeCurrent() - 900 || iTime(s, PERIOD_M5, 1) < b0 - 1200 || bN <= 0 || bN < TimeCurrent() - span) { readyAt[p] = 0; Why(p, "loading 5-minute history"); return; }
   if(readyAt[p] == 0) { readyAt[p] = TimeLocal() + 60; return; }       // give a fresh download a minute to finish
   if(TimeLocal() < readyAt[p]) return;
   double hi = iHigh(s, PERIOD_M5, iHighest(s, PERIOD_M5, MODE_HIGH, RangeBars, 1)), lo = iLow(s, PERIOD_M5, iLowest(s, PERIOD_M5, MODE_LOW, RangeBars, 1));
   RefreshRates();
   double bid = MarketInfo(s, MODE_BID), ask = MarketInfo(s, MODE_ASK), pt = MarketInfo(s, MODE_POINT), sp = ask - bid;
   int dg = (int)MarketInfo(s, MODE_DIGITS);
   if(bid <= 0 || pt <= 0 || hi <= lo || lo <= 0) return;
   if(iHigh(s, PERIOD_M5, 0) >= hi || iLow(s, PERIOD_M5, 0) <= lo) { Why(p, "price is breaking the range right now, waiting"); return; }
   if(sp > MaxSpreadPoints * pt) { Why(p, "spread too wide, waiting"); return; }
   double R = hi - lo, be = NormalizeDouble(hi + sp, dg), se = NormalizeDouble(lo, dg);
   double bt = NormalizeDouble(hi + RewardR * R, dg), st = NormalizeDouble(lo - RewardR * R, dg);
   double lvl = MarketInfo(s, MODE_STOPLEVEL) * pt;
   if(be - ask <= lvl || bid - se <= lvl) { Why(p, "price at the edge of the range, waiting"); return; }

   double eq = AccountEquity(), per1 = (be - se) * PerPrice(s), minL = MarketInfo(s, MODE_MINLOT), step = MarketInfo(s, MODE_LOTSTEP);
   if(eq <= 0 || per1 <= 0 || minL <= 0 || step <= 0) return;
   double lots = MathFloor(eq * RiskPct / 100.0 / per1 / step + 1e-6) * step;
   lots = NormalizeDouble(MathMin(MathMax(lots, minL), MarketInfo(s, MODE_MAXLOT)), 2);
   double risk = lots * per1;
   if(risk > eq * MaxTradeRiskPct / 100.0) { Why(p, "smallest trade is too big for the balance, waiting for a smaller range"); return; }
   if(OpenRisk() + risk > eq * MaxTotalRiskPct / 100.0) { Why(p, "too much already at risk, waiting"); return; }

   lastDraw[p] = TimeCurrent(); lastWhy[p] = "";
   datetime expiry = TimeCurrent() + ReloadMinutes * 60;
   PrintFormat("%s: 8h range %.3f-%.3f, %.2f lots, risk $%.2f (%.1f%%), spread %.1f pips", s, lo, hi, lots, risk, 100 * risk / eq, sp / pt / 10);
   Place(s, OP_BUYSTOP, lots, be, se, bt, MagicBase, expiry);
   Place(s, OP_SELLSTOP, lots, se, be, st, MagicBase, expiry);
}

void Place(string s, int cmd, double lots, double price, double sl, double tp, int magic, datetime expiry)
{
   string side = cmd == OP_BUYSTOP ? "BuyStop" : "SellStop";
   if(!LiveTrading) { PrintFormat("WOULD place %s %s %.2f lots @ %.3f SL %.3f TP %.3f (LiveTrading is off)", s, side, lots, price, sl, tp); return; }
   ResetLastError();
   int t = OrderSend(s, cmd, lots, price, 30, sl, tp, "Fireworks", magic, expiry, cmd == OP_BUYSTOP ? clrDodgerBlue : clrCrimson);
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
