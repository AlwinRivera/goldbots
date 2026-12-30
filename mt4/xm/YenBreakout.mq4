//+------------------------------------------------------------------+
//| YenBreakout.mq4 - daily breakout, long-term account (Dec 31 2026)|
//| Real orders on GBPJPY, EURJPY, AUDJPY only. Eight other pairs    |
//| are only written to the log, to collect a practice record.       |
//| Once per pair per day: buy stop at yesterday's high, sell stop   |
//| at yesterday's low, stop at the other side, target 2x the risk.  |
//| If yesterday's range is already broken: the last 24 hours' range.|
//| Orders sit on XM's server, the laptop can be off afterwards.     |
//| Attach to ONE GBPJPYm# 5-minute chart.                           |
//+------------------------------------------------------------------+
#property strict
#property version "1.00"
#define NP 11
#define NLIVE 3

input bool     LiveTrading     = false;  // SAFETY: false = only log. YOU switch this to true.
input string   StartFrom       = "2027.01.04 02:00"; // No real orders before this server time (Mon Jan 4, 8 AM Philippines)
input double   RiskPct         = 1.0;    // Risk per trade, % of equity. XM's smallest lot forces more on a small account
input double   MaxTradeRiskPct = 25.0;   // Skip a trade if the smallest lot risks more than this %
input double   TwoPairsFrom    = 50.0;   // Below this equity: one pair at a time. Above: two
input double   ThreePairsFrom  = 80.0;   // Above this equity: three pairs at a time
input double   RewardR         = 2.0;    // Target = this x risk
input int      MaxSpreadPoints = 60;
input int      MagicNumber     = 660081;
input bool     UseNotify       = true;   // Telegram alerts

string   PAIRS[NP] = {"GBPJPYm#", "EURJPYm#", "AUDJPYm#", "USDJPYm#", "CADJPYm#", "NZDJPYm#", "GBPUSDm#", "CHFJPYm#", "EURUSDm#", "USDCADm#", "AUDUSDm#"};   // first three trade for real
datetime doneDay[NP];
string   lastWhy[NP];
string   gTgToken = "", gTgChat = "", gAcct = "";
int      gKnown[];
datetime gLastHb = 0;
bool     SendHeartbeat = true;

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


int NOpenCount()
{
   int n = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderType() <= OP_SELL) n++;
   return(n);
}

void NHeartbeat()
{
   if(!SendHeartbeat || IsTesting() || false) return;   // one heartbeat per account: the gold chart
   if(gLastHb > 0 && TimeLocal() - gLastHb < 300) return;
   if(!IsConnected() || !IsExpertEnabled()) return;
   gLastHb = TimeLocal();
   string lang = (gAcct == "FTMO") ? "ab" : "aa";
   NPost("setMyShortDescription", "language_code=" + lang + "&short_description=" + NUrl("hb " + IntegerToString((int)TimeGMT()) + " " + gAcct +
         " b=" + DoubleToString(AccountBalance(), 2) + " e=" + DoubleToString(AccountEquity(), 2) + " o=" + IntegerToString(NOpenCount())));
}

// open a 5-minute chart of this pair if there is none, so its price history stays complete
void NeedChart(string sym)
{
   for(long c = ChartFirst(); c >= 0; c = ChartNext(c)) if(ChartSymbol(c) == sym && ChartPeriod(c) == PERIOD_M5) return;
   if(ChartOpen(sym, PERIOD_M5) == 0) PrintFormat("could not open a chart for %s, error %d", sym, GetLastError());
}

int OnInit()
{
   if(StringFind(Symbol(), "GBPJPYm") != 0) { Alert("YenBreakout: attach it to one GBPJPYm# chart only"); return(INIT_FAILED); }
   if(!IsDemo() && StringFind(AccountCompany(), "XM") < 0) { Alert("YenBreakout is for the XM account only"); return(INIT_FAILED); }
   ArrayInitialize(doneDay, 0); ArrayResize(gKnown, 0);
   for(int i = 0; i < NP; i++) { lastWhy[i] = ""; SymbolSelect(PAIRS[i], true); iTime(PAIRS[i], PERIOD_D1, 0); iTime(PAIRS[i], PERIOD_M5, 0); if(i < NLIVE) NeedChart(PAIRS[i]); }
   NotifyInit();
   for(int k = OrdersTotal() - 1; k >= 0; k--)
      if(OrderSelect(k, SELECT_BY_POS, MODE_TRADES) && OrderMagicNumber() == MagicNumber && OrderType() <= OP_SELL) { int n = ArraySize(gKnown); ArrayResize(gKnown, n + 1); gKnown[n] = OrderTicket(); }
   PrintFormat("YenBreakout started: Live=%s from %s, risk %.1f%% (max %.0f%%), pairs at once: 1 below $%.0f, 2 below $%.0f, then 3", LiveTrading ? "YES" : "no (log only)", StartFrom, RiskPct, MaxTradeRiskPct, TwoPairsFrom, ThreePairsFrom);
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTick()  { Work(); }
void OnTimer() { Work(); }

void Why(int p, string w) { if(w != lastWhy[p]) { lastWhy[p] = w; Print(PAIRS[p], ": ", w); } }
double PerPrice(string s) { double ts = MarketInfo(s, MODE_TICKSIZE); return(ts > 0 ? MarketInfo(s, MODE_TICKVALUE) / ts : 0); }

bool UsedToday(string s, datetime day)   // survives restarts
{
   for(int pass = 0; pass < 2; pass++)
      for(int i = (pass ? OrdersTotal() : OrdersHistoryTotal()) - 1; i >= 0; i--)
         if(OrderSelect(i, SELECT_BY_POS, pass ? MODE_TRADES : MODE_HISTORY) && OrderSymbol() == s && OrderMagicNumber() == MagicNumber && OrderOpenTime() >= day) return(true);
   return(false);
}

bool PairBusy(string s) { for(int i = OrdersTotal() - 1; i >= 0; i--) if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == s && OrderMagicNumber() == MagicNumber) return(true); return(false); }
int  BusyPairs() { int n = 0; for(int p = 0; p < NLIVE; p++) if(PairBusy(PAIRS[p])) n++; return(n); }

void Work()
{
   static bool inWork = false;
   if(inWork) return;
   inWork = true;
   NHeartbeat();
   Trades();
   datetime now = TimeCurrent(), day = now - (now % 86400);
   int dow = TimeDayOfWeek(now), hr = TimeHour(now);
   if(IsConnected() && dow >= 1 && dow <= 5 && hr >= 2 && hr < 23)
      for(int p = 0; p < NP; p++) if(doneDay[p] != day) Setup(p, day);
   inWork = false;
}

void Setup(int p, datetime day)
{
   string s = PAIRS[p];
   bool real = p < NLIVE && LiveTrading && TimeCurrent() >= StringToTime(StartFrom);
   if(real)
   {
      if(!IsTradeAllowed() || !IsExpertEnabled()) { Why(p, "AutoTrading is off or busy"); return; }
      if(PairBusy(s)) { Why(p, "a trade or order is still open"); return; }
      if(UsedToday(s, day)) { doneDay[p] = day; return; }
      double eq0 = AccountEquity(); int cap = eq0 >= ThreePairsFrom ? 3 : eq0 >= TwoPairsFrom ? 2 : 1;
      if(BusyPairs() >= cap) { Why(p, StringFormat("only %d pair(s) at a time at this balance", cap)); return; }
   }
   if(iTime(s, PERIOD_D1, 0) < day || iTime(s, PERIOD_D1, 1) <= 0) { Why(p, "loading daily history"); return; }
   double hi = iHigh(s, PERIOD_D1, 1), lo = iLow(s, PERIOD_D1, 1), th = iHigh(s, PERIOD_D1, 0), tl = iLow(s, PERIOD_D1, 0);
   if(hi <= lo || lo <= 0 || th <= 0) { Why(p, "loading daily history"); return; }
   datetime expiry = day + 23 * 3600; string kind = "yesterday";
   if(th >= hi || tl <= lo)
   {
      datetime b0 = iTime(s, PERIOD_M5, 0), b287 = iTime(s, PERIOD_M5, 287);
      double pt0 = MarketInfo(s, MODE_POINT);
      hi = iHigh(s, PERIOD_M5, iHighest(s, PERIOD_M5, MODE_HIGH, 288, 0)); lo = iLow(s, PERIOD_M5, iLowest(s, PERIOD_M5, MODE_LOW, 288, 0));
      if(b0 < TimeCurrent() - 900 || b287 <= 0 || b287 < TimeCurrent() - 5 * 86400 || hi <= lo || lo <= 0 || hi < th - pt0 || lo > tl + pt0) { Why(p, "loading 5-minute history"); return; }
      expiry = TimeCurrent() + 86400; kind = "24h";
   }
   RefreshRates();
   double bid = MarketInfo(s, MODE_BID), ask = MarketInfo(s, MODE_ASK), pt = MarketInfo(s, MODE_POINT), sp = ask - bid, lvl = MarketInfo(s, MODE_STOPLEVEL) * pt;
   int dg = (int)MarketInfo(s, MODE_DIGITS);
   if(bid <= 0 || pt <= 0 || sp > MaxSpreadPoints * pt) { Why(p, "spread too wide, waiting"); return; }
   double R = hi - lo, be = NormalizeDouble(hi + sp, dg), se = NormalizeDouble(lo, dg), bt = NormalizeDouble(hi + RewardR * R, dg), st = NormalizeDouble(lo - RewardR * R, dg);
   if(be - ask <= lvl || bid - se <= lvl) { Why(p, "price at the edge of the range, waiting"); return; }
   double eq = AccountEquity(), per1 = (be - se) * PerPrice(s), minL = MarketInfo(s, MODE_MINLOT), step = MarketInfo(s, MODE_LOTSTEP);
   if(per1 <= 0 || minL <= 0 || step <= 0) return;
   double lots = NormalizeDouble(MathMin(MathMax(MathFloor(eq * RiskPct / 100.0 / per1 / step + 1e-6) * step, minL), MarketInfo(s, MODE_MAXLOT)), 2), risk = lots * per1;
   PrintFormat("SETUP,%s,%s,%s,buy %s,sell %s,buyTP %s,sellTP %s,lots %.2f,risk $%.2f (%.0f%%)", real ? "REAL" : p < NLIVE ? "LOG" : "WATCH", s, kind, DoubleToString(be, dg), DoubleToString(se, dg), DoubleToString(bt, dg), DoubleToString(st, dg), lots, risk, eq > 0 ? 100 * risk / eq : 0);
   doneDay[p] = day; lastWhy[p] = "";
   if(!real) return;
   if(eq <= 0 || risk > eq * MaxTradeRiskPct / 100.0) { Why(p, "smallest trade is too big for the balance today, skipped"); return; }
   Place(s, OP_BUYSTOP, lots, be, se, bt, expiry);
   Place(s, OP_SELLSTOP, lots, se, be, st, expiry);
}

void Place(string s, int cmd, double lots, double price, double sl, double tp, datetime expiry)
{
   ResetLastError();
   int t = OrderSend(s, cmd, lots, price, 30, sl, tp, "YenBreakout", MagicNumber, expiry, cmd == OP_BUYSTOP ? clrDodgerBlue : clrCrimson);
   if(t < 0) PrintFormat("%s %s failed: error %d", s, cmd == OP_BUYSTOP ? "BuyStop" : "SellStop", GetLastError());
   else PrintFormat("PLACED %s %s #%d %.2f lots @ %.3f SL %.3f TP %.3f", s, cmd == OP_BUYSTOP ? "BuyStop" : "SellStop", t, lots, price, sl, tp);
}

// announce opened/closed trades
void Trades()
{
   int cur[]; ArrayResize(cur, 0);
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      if(!OrderSelect(i, SELECT_BY_POS, MODE_TRADES) || OrderMagicNumber() != MagicNumber || OrderType() > OP_SELL) continue;
      int t = OrderTicket();
      if(!OrderSelect(t, SELECT_BY_TICKET) || OrderCloseTime() > 0) continue;
      int n = ArraySize(cur); ArrayResize(cur, n + 1); cur[n] = t;
      bool known = false;
      for(int k = 0; k < ArraySize(gKnown); k++) if(gKnown[k] == t) known = true;
      if(known) continue;
      double r = OrderLots() * MathAbs(OrderOpenPrice() - OrderStopLoss()) * PerPrice(OrderSymbol());
      TgSend("Yen breakout opened " + (OrderType() == OP_BUY ? "BUY " : "SELL ") + DoubleToString(OrderLots(), 2) + " " + OrderSymbol() + " @ " + DoubleToString(OrderOpenPrice(), (int)MarketInfo(OrderSymbol(), MODE_DIGITS)) +
             "\nSL " + DoubleToString(OrderStopLoss(), (int)MarketInfo(OrderSymbol(), MODE_DIGITS)) + " - TP " + DoubleToString(OrderTakeProfit(), (int)MarketInfo(OrderSymbol(), MODE_DIGITS)) + "\nRisk $" + DoubleToString(r, 2));
   }
   for(int j = 0; j < ArraySize(gKnown); j++)
   {
      bool still = false;
      for(int q = 0; q < ArraySize(cur); q++) if(cur[q] == gKnown[j]) still = true;
      if(still || !OrderSelect(gKnown[j], SELECT_BY_TICKET, MODE_HISTORY) || OrderCloseTime() == 0) continue;
      double pl = OrderProfit() + OrderSwap() + OrderCommission();
      TgSend("Yen breakout " + (pl >= 0 ? "WIN +$" : "LOSS -$") + DoubleToString(MathAbs(pl), 2) + " " + OrderSymbol() + "\nBalance: $" + DoubleToString(AccountBalance(), 2));
   }
   ArrayResize(gKnown, ArraySize(cur));
   for(int z = 0; z < ArraySize(cur); z++) gKnown[z] = cur[z];
}
//+------------------------------------------------------------------+
