"""The Pierogi Availability app: what each restaurant has left today.

An output port of Pierogi Availability, owned by the Restaurants team. The restaurant managers open it at 7:00,
Babcia Zosia at 15:00 to decide on an evening van. It reads the product's table through the data contract:
data.py does that part, you build the page here.

    uv run streamlit run app.py      (it reloads when you save: pick "Always rerun" in the page's menu)

Streamlit in five lines: https://docs.streamlit.io/develop/api-reference
  st.title / st.caption / st.markdown    text
  st.success / st.warning / st.error     coloured boxes
  st.selectbox / st.slider               inputs, they return the value picked
  st.dataframe / st.bar_chart            tables and charts from a pandas DataFrame
  st.columns                             side by side
"""

from datetime import datetime

import streamlit as st

import data

st.set_page_config(page_title="Pierogi Availability", page_icon="🥟", layout="wide")
contract = data.contract()

# TODO 2.1 · The header, from the contract: the product's name as the title, its purpose under it, and who owns it
#   with the channel to ask questions. What the contract says, the app shows: change the contract, the page follows.
#   contract["name"], contract["description"]["purpose"], contract["team"]["name"], contract["support"][0]["channel"]
st.title("TODO")


# TODO 2.2 · Is the data fresh? Show when it last landed and how old it is, against the contract's promise:
#   green (st.success) when it keeps the promise, red (st.error) when it does not. Readers hear it from us first.
#   updated = data.latest_update()                                  a timestamp with its time zone
#   age_hours = (datetime.now(updated.tzinfo) - updated).total_seconds() / 3600
#   data.promised_hours()                                           the promise in hours, None if there is none
#   To try the red box: `uv run mock_snowflake.py late` in mock-snowflake, then `uv run dbt build` in pierogi-availability.


# TODO 2.3 · Pick a restaurant and show its flavours today.
#   rs = data.restaurants()                 restaurant_id, restaurant_name
#   data.today(restaurant_id)               flavour_name, portions_delivered, portions_sold, portions_left, sold_out_at
#   A st.selectbox on the names, then st.dataframe. Nicer: column_config to rename the columns.
#   Early in the morning (or when the van is late) today is empty: say so with st.info, then st.stop().


# TODO 2.4 · Babcia Zosia's 15:00 decision: which flavours are running low tonight?
#   A st.slider for the threshold (default 5 portions), then one st.warning per flavour below it,
#   and st.error for those already sold out. Put it next to the table with st.columns.


# Stretch · Six weeks of sell-outs in this restaurant, by flavour.
#   data.sold_out_days(restaurant_id)       flavour_name, sold_out_days, days        st.bar_chart
