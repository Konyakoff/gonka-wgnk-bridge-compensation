"""Что если: прежнее правило v0.1 (адреса, связанные простым переводом WGNK, — один владелец). Цена правила «один адрес — один человек»."""
import sys; sys.path.insert(0, "/v3/01_external_review/independent_review")
from lib_whatif import *
exploit_model.GROUP_BY_PLAIN_TRANSFERS = True
w, s = run("work_grouped")
d = diff(w, s, "s11_grouped")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print(d[["address", "v1_change_usd", "v2_change_usd", "v3_change_usd"]].sort_values("v1_change_usd").to_string())
