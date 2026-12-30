//+------------------------------------------------------------------+
//| CoinFlip.mq4 - full-margin coin flips on GBPUSDm# (Round 54)     |
//| A PURE GAMBLE the user chose knowingly. Bets against the last M5 |
//| candle. Still loses on average after the spread. Then again.     |
//| Wins about 40% of flips. Stop and target sit on XM's server.     |
//| New flips 01:00-23:40 server (7 AM - 5:40 AM PHT), Mon-Fri.      |
//+------------------------------------------------------------------+
#property strict
#property version "1.10"

input bool     LiveTrading   = false;   // SAFETY: false = only log. YOU switch this to true.
input double   MarginPct     = 95.0;    // % of the balance used as margin on every flip
input double   WinPct        = 100.0;   // Take profit: gain this % of the balance (100 = double)
input double   LossPct       = 80.0;    // Stop loss: lose this % (XM force-closes a little further out)
input double   GoalBalance   = 100000;  // Stop flipping here
input double   MaxLots       = 6000;
input int      MaxSpreadPoints = 30;    // Wait while spread is wider than this
input int      MagicNumber   = 660071;
input bool     UseNotify     = true;    // Telegram message for every flip

string   gTgToken = "", gTgChat = "", gAcct = "";
datetime gLastHb = 0, gNext = 0;
bool     SendHeartbeat = true;
int      gHad = 0;
double   gBal = 0;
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
   if(StringFind(Symbol(), "GBPUSDm") != 0) { Alert("CoinFlip: attach it to a GBPUSDm# chart only"); return(INIT_FAILED); }
   if(!IsDemo() && StringFind(AccountCompany(), "XM") < 0) { Alert("CoinFlip is for the XM account only"); return(INIT_FAILED); }
   NotifyInit(); MathSrand(GetTickCount());
   gHad = Own(); gWhy = ""; gNext = 0; if(gHad == 0) gBal = AccountBalance();
   if(!GlobalVariableCheck("FLIP_WINS")) GlobalVariableSet("FLIP_WINS", 0);
   PrintFormat("CoinFlip started: Live=%s Margin=%.0f%% Win=+%.0f%% Loss=-%.0f%% Goal=%.0f", LiveTrading ? "YES" : "no (log only)", MarginPct, WinPct, LossPct, GoalBalance);
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTick()  { Work(); }
void OnTimer() { Work(); }

void Why(string w) { if(w != gWhy) { gWhy = w; Print("Waiting: ", w); } }
int Own() { int n = 0; for(int i = OrdersTotal() - 1; i >= 0; i--) if(OrderSelect(i, SELECT_BY_POS, MODE_TRADES) && OrderSymbol() == Symbol() && OrderMagicNumber() == MagicNumber) n++; return(n); }

void Work()
{
   static bool inWork = false;
   if(inWork) return;
   inWork = true;
   NHeartbeat();
   int n = Own();
   if(gHad > 0 && n == 0)                      // a flip just finished
   {
      double pl = AccountBalance() - gBal;
      double wins = pl > 0 ? GlobalVariableGet("FLIP_WINS") + 1 : 0;
      GlobalVariableSet("FLIP_WINS", wins);
      PrintFormat("FLIP %s: %.2f, balance %.2f, wins in a row %.0f", pl > 0 ? "WON" : "LOST", pl, AccountBalance(), wins);
      TgSend((pl > 0 ? "Flip WON +$" : "Flip lost -$") + DoubleToString(MathAbs(pl), 2) + "\nBalance: $" + DoubleToString(AccountBalance(), 2) + "\nWins in a row: " + DoubleToString(wins, 0));
   }
   gHad = n;
   if(n == 0) { gBal = AccountBalance(); Flip(); gHad = Own(); }
   inWork = false;
}

void Flip()
{
   if(!IsConnected() || TimeLocal() < gNext) return;
   if(LiveTrading && (!IsTradeAllowed() || !IsExpertEnabled())) { Why("AutoTrading is off or busy"); return; }
   if(OrdersTotal() > 0) { Why("other trades or orders are still open"); return; }
   int dow = TimeDayOfWeek(TimeCurrent()), m = TimeHour(TimeCurrent()) * 60 + TimeMinute(TimeCurrent());
   if(dow < 1 || dow > 5 || m < 60 || m >= 1420) { Why("daily reset, spreads jump: next flip after 7 AM PHT"); return; }
   double eq = AccountEquity();
   if(eq >= GoalBalance) { Why("goal reached!"); return; }
   RefreshRates();
   double sp = Ask - Bid, mr = MarketInfo(Symbol(), MODE_MARGINREQUIRED), ts = MarketInfo(Symbol(), MODE_TICKSIZE), tv = MarketInfo(Symbol(), MODE_TICKVALUE);
   double step = MarketInfo(Symbol(), MODE_LOTSTEP), minL = MarketInfo(Symbol(), MODE_MINLOT), maxL = MarketInfo(Symbol(), MODE_MAXLOT);
   if(mr <= 0 || ts <= 0 || tv <= 0 || step <= 0 || Ask <= 0) return;
   if(sp > MaxSpreadPoints * Point) { Why("spread too wide"); return; }
   double use = eq * MarginPct / 100.0;
   if(use / mr > maxL) use = eq * MathMin(MarginPct, 85.0) / 100.0;          // several orders: leave room for the spread between them
   double lots = NormalizeDouble(MathFloor(MathMin(use / mr, MaxLots) / step + 1e-6) * step, 2);
   if(lots < minL) { Why("balance too small for another flip. Game over"); return; }
   double pp = tv / ts, win = eq * WinPct / 100.0 / (lots * pp), loss = eq * LossPct / 100.0 / (lots * pp);
   if(loss < sp * 2 + MarketInfo(Symbol(), MODE_STOPLEVEL) * Point) { Why("spread too big for this flip"); return; }
   // Round 55: betting against the last closed 5-minute candle wins 40.9% instead of 39.4% (100/80) and 30.9% instead of 29.1% (30/25)
   double mv = iClose(NULL, PERIOD_M5, 1) - iOpen(NULL, PERIOD_M5, 1);
   bool buy = MathAbs(mv) < Point / 2 ? MathRand() > 16383 : mv < 0;
   double e = buy ? Ask : Bid, sl = NormalizeDouble(buy ? e - loss : e + loss, Digits), tp = NormalizeDouble(buy ? e + win : e - win, Digits);
   gNext = TimeLocal() + (LiveTrading ? 60 : 3600); gWhy = "";
   PrintFormat("%s %s %.2f lots @ %.5f, stop %.5f (-$%.2f), target %.5f (+$%.2f)%s", LiveTrading ? "FLIP" : "WOULD flip", buy ? "BUY" : "SELL", lots, e, sl, eq * LossPct / 100.0, tp, eq * WinPct / 100.0, LiveTrading ? "" : " (LiveTrading is off)");
   if(!LiveTrading) return;
   double left = lots; int opened = 0;
   while(left >= minL - 1e-9)
   {
      double part = NormalizeDouble(MathMin(left, maxL), 2);
      RefreshRates(); ResetLastError();
      if(OrderSend(Symbol(), buy ? OP_BUY : OP_SELL, part, buy ? Ask : Bid, 20, sl, tp, "CoinFlip", MagicNumber, 0, buy ? clrDodgerBlue : clrCrimson) < 0) { PrintFormat("order failed: %.2f lots, error %d", part, GetLastError()); break; }
      opened++; left -= part;
   }
   if(opened > 0) TgSend("Coin in the air: " + (buy ? "BUY " : "SELL ") + DoubleToString(lots - left, 2) + " GBPUSD\nBet: $" + DoubleToString(eq, 2) + "  ->  double or lose about " + DoubleToString(LossPct, 0) + "%");
}
//+------------------------------------------------------------------+
