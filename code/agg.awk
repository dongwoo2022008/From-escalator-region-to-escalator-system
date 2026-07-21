# Fast per-year MDIS aggregation (alternative to mdis_parse.py for large files).
# Usage: awk -f agg.awk -v out=mdis_age_YYYY.txt map.txt <mdis_year.csv>
#   map.txt: comma-separated raw_code,panel_code (harmonisation map)
# Emits lines: "I panel_age count" (inflow) and "O panel_age count" (outflow).
# Drops Yeongi-gun (44730); excludes within-municipality moves (D1); caps age at 100.
BEGIN{FS=","}
NR==FNR{map[$1]=$2; next}
{
  d=($1*1000)+$2; o=($7*1000)+$8;
  if(d==44730||o==44730) next;
  pd=(d in map)?map[d]:"";
  po=(o in map)?map[o]:"";
  if(pd==""){unk[d]++; next}
  if(po==""){unk[o]++; next}
  for(i=12;i<=39;i+=3){
    a=$i; if(a=="") continue;
    ai=a+0; if(ai>100)ai=100;
    np++;
    if(pd==po){selfm++; continue}
    IN[pd"_"ai]++; OUT[po"_"ai]++;
  }
  nr++;
}
END{
  for(k in IN) print "I",k,IN[k] > out;
  for(k in OUT) print "O",k,OUT[k] > out;
  unkTot=0; for(u in unk)unkTot+=unk[u];
  printf "rec=%d persons=%d self=%d unkTot=%d\n", nr, np, selfm, unkTot;
}
