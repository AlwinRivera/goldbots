// Diagnostic: prints the broker values the bots use for sizing, then removes itself.
#property strict
int OnInit()
{
   string s = Symbol();
   PrintFormat("SpecCheck %s: TICKVALUE=%.6f TICKSIZE=%.6f POINT=%.6f DIGITS=%d LOTSTEP=%.2f MINLOT=%.2f MARGINREQUIRED=%.4f STOPLEVEL=%.0f SPREAD=%.0f LEVERAGE=%d FREEMARGIN=%.2f",
      s, MarketInfo(s, MODE_TICKVALUE), MarketInfo(s, MODE_TICKSIZE), MarketInfo(s, MODE_POINT), (int)MarketInfo(s, MODE_DIGITS),
      MarketInfo(s, MODE_LOTSTEP), MarketInfo(s, MODE_MINLOT), MarketInfo(s, MODE_MARGINREQUIRED), MarketInfo(s, MODE_STOPLEVEL),
      MarketInfo(s, MODE_SPREAD), AccountLeverage(), AccountFreeMargin());
   PrintFormat("SpecCheck2 %s: SPREAD=%.0f LEV=%d FM=%.2f TIME=%s", s, MarketInfo(s, MODE_SPREAD), AccountLeverage(), AccountFreeMargin(), TimeToString(TimeCurrent()));
   PrintFormat("SpecCheck3 %s: D1 hi1=%.3f lo1=%.3f hi0=%.3f lo0=%.3f bid=%.3f t0=%s", s, iHigh(s,PERIOD_D1,1), iLow(s,PERIOD_D1,1), iHigh(s,PERIOD_D1,0), iLow(s,PERIOD_D1,0), MarketInfo(s,MODE_BID), TimeToString(iTime(s,PERIOD_D1,0)));
   ExpertRemove();
   return(INIT_SUCCEEDED);
}
void OnTick() {}
