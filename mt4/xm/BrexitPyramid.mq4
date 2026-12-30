//+------------------------------------------------------------------+
//| BrexitPyramid.mq4 - one-day trend pyramid on GBPUSDm# (Round 49) |
//| A GAMBLE near full margin, chosen knowingly by the user: most    |
//| days lose most of the money (32% end under $1 since 2012).       |
//| Enter on the break of the last hour's range, stop 20 pips behind,|
//| add with the profits as price moves, stop follows the best close.|
//| Trades 02:00-18:00 server (8 AM - midnight PHT), flat at the end.|
//| Waits until no other trade or order is open on the account.      |
//+------------------------------------------------------------------+
#property strict
#property version "1.10"

input bool     LiveTrading   = false;  // SAFETY: false = only log. YOU switch this to true.
input double   BetPct        = 50.0;   // % of equity lost if the stop is hit
input double   TrailPips     = 20.0;   // Stop distance behind the best close
input int      RangeBars     = 12;     // Entry: break of the last 12 five-minute bars (1 hour)
input double   MaxMarginPct  = 80.0;   // Never use more than this % of equity as margin
input double   MaxLots       = 6000;   // Total size cap
input int      MaxOrders     = 150;    // XM is reported to allow 200 in total
input int      MaxSpreadPoints = 30;   // No entry or add while spread is wider than this
input string   StopAt        = "2026.12.31 18:00"; // Close everything and stop here (server) = New Year in Cebu
input int      MagicNumber   = 660061;
input bool     UseNotify     = true;   // Telegram alerts

string   gTgToken = "", gTgChat = "", gAcct = "";
datetime gLastHb = 0, gBar = 0, gTryBar = 0;
bool     SendHeartbeat = true;
int      gHad = 0;           // own open orders at the last look
double   gBalBefore = 0;
string   gWhy = "";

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
   EventSetTimer(5);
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

int OnInit()
{
   if(StringFind(Symbol(), "GBPUSDm") != 0 || Period() != PERIOD_M5) { Alert("BrexitPyramid: attach it to a GBPUSDm# 5-minute chart only"); return(INIT_FAILED); }
   if(!IsDemo() && StringFind(AccountCompany(), "XM") < 0) { Alert("BrexitPyramid is for the XM account only"); return(INIT_FAILED); }
   NotifyInit();
   gBar = Time[0]; gHad = Own(); gBalBefore = AccountBalance(); gWhy = "";
   PrintFormat("BrexitPyramid started: Live=%s Bet=%.0f%% Trail=%.0f pips MaxMargin=%.0f%% StopAt=%s", LiveTrading ? "YES" : "no (log only)", BetPct, TrailPips, MaxMarginPct, StopAt);
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTick()  { Work(); }
void OnTimer() { Work(); }

void Why(string w) { if(w != gWhy) { gWhy = w; Print("Waiting: ", w); } }

double PerPrice() { double ts = MarketInfo(Symbol(), MODE_TICKSIZE); return(ts > 0 ? MarketInfo(Symbol(), MODE_TICKVALUE) / ts : 0); }   // money per 1.0 move per lot

bool Mine() { return(OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber && OrderType() <= OP_SELL); }

int Own() { int n = 0; for(int i = OrdersTotal() - 1; i >= 0; i--) if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && Mine()) n++; return(n); }

int Others() { int n = 0; for(int i = OrdersTotal() - 1; i >= 0; i--) if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && !Mine()) n++; return(n); }

// direction, size and stop of the running pyramid
void State(int &dir, double &lots, double &stop)
{
   dir = 0; lots = 0; stop = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && Mine())
      {
         dir = OrderType() == OP_BUY ? 1 : -1; lots += OrderLots();
         double sl = OrderStopLoss();
         if(sl > 0 && (stop == 0 || (dir > 0 ? sl > stop : sl < stop))) stop = sl;
      }
}

void CloseAll(string reason)
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && Mine())
      {
         RefreshRates();
         if(!OrderClose(OrderTicket(), OrderLots(), OrderType() == OP_BUY ? Bid : Ask, 50, clrOrange)) PrintFormat("close failed #%d: error %d", OrderTicket(), GetLastError());
         else PrintFormat("closed #%d: %s", OrderTicket(), reason);
      }
}

// how many lots in total this equity allows for a stop 'dist' away (spread included in dist)
double Target(double dist)
{
   double eq = AccountEquity(), pp = PerPrice(), mr = MarketInfo(Symbol(), MODE_MARGINREQUIRED), step = MarketInfo(Symbol(), MODE_LOTSTEP);
   if(eq <= 0 || pp <= 0 || mr <= 0 || step <= 0) return(0);
   double l = MathMin(eq * BetPct / 100.0 / (dist * pp), eq * MaxMarginPct / 100.0 / mr);
   return(MathFloor(MathMin(l, MaxLots) / step + 1e-6) * step);
}

double Send(int dir, double lots, double sl)   // in parts of at most the broker's maximum lot; returns what was opened
{
   double done = 0, mx = MarketInfo(Symbol(), MODE_MAXLOT), mn = MarketInfo(Symbol(), MODE_MINLOT);
   while(lots - done >= mn - 1e-9 && Own() < MaxOrders)
   {
      double part = NormalizeDouble(MathMin(lots - done, mx), 2);
      RefreshRates(); ResetLastError();
      int t = OrderSend(Symbol(), dir > 0 ? OP_BUY : OP_SELL, part, dir > 0 ? Ask : Bid, 30, NormalizeDouble(sl, Digits), 0, "Pyramid", MagicNumber, 0, dir > 0 ? clrDodgerBlue : clrCrimson);
      if(t < 0) { PrintFormat("order failed: %.2f lots, error %d", part, GetLastError()); break; }
      done += part;
   }
   return(done);
}

void Work()
{
   static bool inWork = false;
   if(inWork) return;
   inWork = true;
   NHeartbeat();
   Step();
   Report();
   inWork = false;
}

void Report()
{
   int n = Own();
   if(gHad > 0 && n == 0)
      TgSend("Pyramid closed: " + (AccountBalance() >= gBalBefore ? "+$" : "-$") + DoubleToString(MathAbs(AccountBalance() - gBalBefore), 2) + "\nBalance: $" + DoubleToString(AccountBalance(), 2));
   if(n == 0) gBalBefore = AccountBalance();
   gHad = n;
}

void Step()
{
   if(!IsConnected()) return;
   datetime now = TimeCurrent();
   int dow = TimeDayOfWeek(now), hr = TimeHour(now);
   bool over = now >= StringToTime(StopAt), hours = dow >= 1 && dow <= 5 && hr >= 2 && hr < 18;
   bool newBar = Time[0] != gBar; gBar = Time[0];
   if(LiveTrading && (!IsTradeAllowed() || !IsExpertEnabled())) { Why("AutoTrading is off or busy"); return; }
   int dir; double lots, stop; State(dir, lots, stop);
   if(over || !hours)
   {
      if(dir != 0 && LiveTrading) CloseAll(over ? "New Year" : "outside hours");
      Why(over ? "finished: New Year reached" : "outside trading hours"); return;
   }
   RefreshRates();
   double d = TrailPips * 10 * Point, sp = Ask - Bid, minL = MarketInfo(Symbol(), MODE_MINLOT);
   if(Others() > 0) { if(dir == 0) { Why("other trades or orders are still open on this account"); return; } }

   if(dir != 0) { if(newBar) Grow(dir, lots, stop, d, sp, minL); return; }

   // flat: enter on the break of the last hour's range
   if(Bars < RangeBars + 5 || Time[1] < Time[0] - 1200 || Time[RangeBars] < now - RangeBars * 300 - 3600) { Why("loading 5-minute history"); return; }
   double hi = High[iHighest(NULL, 0, MODE_HIGH, RangeBars, 1)], lo = Low[iLowest(NULL, 0, MODE_LOW, RangeBars, 1)];
   int s = (Bid >= hi && Open[0] < hi) ? 1 : (Bid <= lo && Open[0] > lo) ? -1 : 0;
   if(s == 0) { Why("no breakout yet"); return; }
   if(gTryBar == Time[0]) return;
   if(sp > MaxSpreadPoints * Point) { Why("spread too wide"); return; }
   double t = MathMax(Target(d + sp), minL);
   if(t * (d + sp) * PerPrice() > AccountEquity() * 0.95 || t * MarketInfo(Symbol(), MODE_MARGINREQUIRED) > AccountFreeMargin()) { Why("balance too small for the smallest trade"); return; }
   gTryBar = Time[0]; gWhy = "";
   double sl = s > 0 ? Bid - d : Bid + d + sp;
   PrintFormat("%s %s %.2f lots, stop %.5f, risk $%.2f, equity $%.2f%s", LiveTrading ? "ENTER" : "WOULD enter", s > 0 ? "BUY" : "SELL", t, sl, t * (d + sp) * PerPrice(), AccountEquity(), LiveTrading ? "" : " (LiveTrading is off)");
   if(!LiveTrading) return;
   gBalBefore = AccountBalance();
   double got = Send(s, t, sl);
   if(got > 0) TgSend("Pyramid started: " + (s > 0 ? "BUY " : "SELL ") + DoubleToString(got, 2) + " GBPUSD\nStop " + DoubleToString(sl, Digits) + ", equity $" + DoubleToString(AccountEquity(), 2));
}

// once per closed bar: follow with the stop, then add with the profits
void Grow(int dir, double lots, double stop, double d, double sp, double minL)
{
   double c = Close[1];
   double want = dir > 0 ? c - d : c + d + sp;
   if(stop > 0 && dir * (want - stop) < d / 2) return;                  // best close has not improved by half the trail
   if(dir * (Bid - (c - dir * d)) <= sp) return;                         // price is already back at the new stop
   want = NormalizeDouble(want, Digits);
   if(!LiveTrading) return;
   bool ok = true;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && Mine() && (OrderStopLoss() == 0 || dir * (want - OrderStopLoss()) > Point / 2))
         if(!OrderModify(OrderTicket(), OrderOpenPrice(), want, 0, 0)) { ok = false; PrintFormat("stop move failed #%d: error %d", OrderTicket(), GetLastError()); }
   if(!ok) return;                                                       // never add before every stop has moved
   if(sp > MaxSpreadPoints * Point) return;
   double dist = dir > 0 ? Ask - want : want - Bid;                      // what the added lots lose at the stop
   double add = NormalizeDouble(Target(dist) - lots, 2);
   PrintFormat("stop to %.5f, %.2f lots, equity $%.2f", want, lots, AccountEquity());
   if(add < minL || add * MarketInfo(Symbol(), MODE_MARGINREQUIRED) > AccountFreeMargin()) return;
   double got = Send(dir, add, want);
   if(got > 0) { PrintFormat("added %.2f lots", got); TgSend("Pyramid added " + DoubleToString(got, 2) + " lots, stop " + DoubleToString(want, Digits) + "\nEquity $" + DoubleToString(AccountEquity(), 2)); }
}
//+------------------------------------------------------------------+
