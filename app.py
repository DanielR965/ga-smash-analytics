import pandas as pd
import streamlit as st

from ask import ask, MAX_ROWS

# Page setup: browser tab title and the header text.
st.set_page_config(page_title="GA Smash: Ask the Data")
st.title("Ask the Data")
st.caption("Georgia Smash Ultimate, past 12 months of start.gg data. Ask a question in plain English.")

# A few starter questions so visitors know what works.
with st.expander("Example questions"):
    st.markdown(
        "- Which 5 events had the most entrants?\n"
        "- How many tournaments happened each month?\n"
        "- Which players have won at least 5 events? Show their tag.\n"
        "- What were the biggest upsets (placement much better than seed)?"
    )

question = st.text_input("Your question", placeholder="Which 5 events had the most entrants?")

if st.button("Ask", type="primary") and question.strip():
    with st.spinner("Writing SQL..."):
        try:
            sql, model, cols, rows = ask(question)
        except ValueError as e:
            # validate_sql raises ValueError when a guardrail blocks the query.
            st.error(f"Blocked by a guardrail: {e}")
            st.stop()
        except Exception as e:
            # Turn free-tier API errors into messages a normal person understands.
            msg = str(e)
            if "429" in msg:
                st.error("Hit the free API limit. Try again in a minute.")
            elif "503" in msg or "504" in msg or "timed out" in msg.lower():
                st.error("The model is overloaded right now. Try again in a few seconds.")
            else:
                st.error(f"Something went wrong: {msg[:200]}")
            st.stop()

    st.subheader("Answer")
    st.dataframe(pd.DataFrame(rows, columns=cols), hide_index=True)
    if len(rows) == MAX_ROWS:
        st.caption(f"Showing the first {MAX_ROWS} rows.")

    # Show the SQL so people can check the answer (and see it's not made up).
    with st.expander("SQL used"):
        st.code(sql, language="sql")
        st.caption(f"Written by {model}")