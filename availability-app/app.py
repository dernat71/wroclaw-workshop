"""The Pierogi Availability app: what each restaurant has left today.

An output port of Pierogi Availability, owned by the Restaurants team. The restaurant managers open it at 7:00,
Babcia Zosia at 15:00 to decide on an evening van. It reads the product's table through the data contract
(data.py does that part).

    uv run streamlit run app.py
"""

from datetime import datetime

import streamlit as st

import data

st.set_page_config(page_title="Pierogi Availability", page_icon="🥟", layout="wide")
contract = data.contract()

# 3.1 · The header, from the contract
st.title(f"🥟 {contract['name']}")
st.caption(contract["description"]["purpose"])
owner = next((m["name"] for m in contract["team"].get("members", []) if m.get("role") == "owner"), None)
st.markdown(
    f"Owned by **{contract['team']['name']}**" + (f" ({owner})" if owner else "")
    + f" · contract v{contract['version']} · questions: `{contract['support'][0]['channel']}`"
)

# 3.2 · Is the data fresh, against the promise?
updated = data.latest_update()
age_hours = (datetime.now(updated.tzinfo) - updated).total_seconds() / 3600
promise = data.promised_hours()
if promise is None:
    st.info(f"Data updated {updated:%a %d %b, %H:%M}. The contract makes no promise on freshness.")
elif age_hours <= promise:
    st.success(f"Data updated {updated:%a %d %b, %H:%M}, {age_hours:.1f} h ago. Promise: at most {promise:.0f} h.")
else:
    st.error(
        f"Late data: last update {updated:%a %d %b, %H:%M}, {age_hours:.1f} h ago, the promise is {promise:.0f} h. "
        f"Today's numbers may be missing. The owner knows: `{contract['support'][0]['channel']}`."
    )

# 3.3 · One restaurant, today
rs = data.restaurants()
name = st.selectbox("Restaurant", rs["restaurant_name"])
rid = rs.loc[rs["restaurant_name"] == name, "restaurant_id"].iloc[0]
now = data.today(rid)
if now.empty:
    st.info(f"No data for {name} today yet: the kitchen's van has not been loaded.")
    st.stop()

left, right = st.columns([3, 2])
with left:
    st.subheader("Today")
    st.dataframe(
        now,
        hide_index=True,
        column_config={
            "flavour_name": "Flavour",
            "portions_delivered": "Delivered",
            "portions_sold": "Sold",
            "portions_left": st.column_config.ProgressColumn(
                "Left", format="%d", min_value=0, max_value=int(now["portions_delivered"].max() or 1)
            ),
            "sold_out_at": st.column_config.DatetimeColumn("Sold out at", format="HH:mm"),
        },
    )

# 3.4 · Babcia Zosia's 15:00 decision: what is running low?
with right:
    st.subheader("Running low")
    low = st.slider("Flag flavours with fewer portions left than", 0, 20, 5)
    flagged = now[now["portions_left"] < low]
    if flagged.empty:
        st.success("Nothing is running low.")
    for row in flagged.itertuples():
        if row.portions_left == 0:
            st.error(f"**{row.flavour_name}**: sold out at {row.sold_out_at:%H:%M}.")
        else:
            st.warning(f"**{row.flavour_name}**: {row.portions_left} portions left.")

# Stretch · Six weeks of sell-outs
st.subheader("Sell-outs over the last six weeks")
st.bar_chart(data.sold_out_days(rid), x="flavour_name", y="sold_out_days", x_label="", y_label="Days sold out")
