# The Pierogi Availability app

A Streamlit app on Pierogi Availability's output port, owned by the **Restaurants team**: what each restaurant has
left today. The restaurant managers open it at 7:00, Babcia Zosia at 15:00 to decide on an evening van.

```
data.py     reads the output port through the producer's contract (server, schema, table): done
app.py      the page: part 3, TODO 3.1 to 3.4
```

```sh
uv run streamlit run app.py      # http://localhost:8501
```

On the platform it would run as Streamlit in Snowflake, as one of the product's output ports, with the owner's
rights. The exercise is in the workshop's [README](../README.md), part 3.
