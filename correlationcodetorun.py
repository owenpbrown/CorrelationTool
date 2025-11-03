import yfinance as yf
import pandas as pd 
import plotly.graph_objects as go
import plotly.express as px 
import streamlit as st


#i want to create a tool that measures the correlation between assets and graphs this over time 
#i want to be able to change the time horizon of the correlation tool, and what returns (1d,1w) its correlates it over 
#i want to export this into streamlit

#create the streamlit
st.set_page_config(layout="wide")
st.title("Correlation Tool")

# Initialize session state variables
if "items" not in st.session_state:
    st.session_state['items'] = []

if "step" not in st.session_state:
    st.session_state.step = 1  # start at step 1

# -------- Step 1: Collect Inputs --------
if st.session_state.step == 1:
    #get the tickers
    user_input = st.text_input("Type YFinance Tickers:")

    if st.button("Add"):
        if user_input:
            st.session_state['items'].append(user_input)
            st.success(f"Added: {user_input}")
        else:
            st.warning("Please type something first!")

    st.write("Current List:", st.session_state['items'])

    # Button to move to next step
    if st.button("Next"):
        if st.session_state['items']:  # only allow if list is not empty
            st.session_state['step'] = 2
            st.rerun()  # refresh to show step 2
        else:
            st.warning("Please add at least one item before continuing.")


# -------- Step 2: Do something with the list --------
elif st.session_state['step'] == 2:
    #Dropdown for Correlation Calculators 1d,1w,1m,1y change % 
    return_type = st.selectbox("Select Return Type", options=['1d','5d'])


    #graph options converted into business days 
    range = st.selectbox('Select Correlation Range', options = ['1mo', '6mo','1y'])
    if range == '1mo':
        range = 21
    elif range == '6mo':
        range = 126
    else:
        range = 252

    #download data    
    data = yf.download(st.session_state['items'], period = '5y', interval= return_type, multi_level_index=False, auto_adjust=False)['Close']

    #get returns
    to_correlate = pd.DataFrame(index = data.index, columns = ['Ticker1Returns', 'Ticker2Returns', "correlation", "z-score","Beta(1to2)"])
    to_correlate['Ticker1Returns'] = data.iloc[:,0].pct_change()
    to_correlate['Ticker2Returns'] = data.iloc[:,1].pct_change()
    to_correlate['correlation'] = to_correlate['Ticker1Returns'].rolling(range).corr(to_correlate['Ticker2Returns'])

    #create z-score 
    to_correlate["z-score"] = (to_correlate["correlation"] - to_correlate["correlation"].mean()) / to_correlate["correlation"].std()
    to_correlate["Beta(1to2)"] = to_correlate["correlation"] * to_correlate['Ticker1Returns'].rolling(range).std() / to_correlate['Ticker2Returns'].rolling(range).std()

    to_correlate.dropna(inplace = True)
    
    fig = go.Figure()

    # Rolling correlation line
    fig.add_trace(
        go.Scatter(
            x=to_correlate.index,
            y=to_correlate["correlation"],
            mode="lines",
            name="Rolling Correlation",
            line=dict(color="blue")
        )
    )

    # Z-score line on secondary y-axis
    fig.add_trace(
        go.Scatter(
            x=to_correlate.index,
            y=to_correlate["z-score"],
            mode="lines",
            name="Z-Score",
            line=dict(color="orange", dash="dot"),
            yaxis="y2"
        )
    )

    # Layout with secondary axis
    fig.update_layout(
        title=f"{range} Rolling Correlation & Z-Score ({return_type} Returns)",
        xaxis=dict(title="Date"),
        yaxis=dict(title="Correlation"),
        yaxis2=dict(
            title="Z-Score",
            overlaying="y",
            side="right",
            showgrid=False
        ),
        legend=dict(x=0.01, y=0.99, bordercolor="Black", borderwidth=0.5)
    )

    st.plotly_chart(fig, use_container_width=True)


    #compare beta to weekly returns in small sample
    
    #want to create
    temp_df = pd.DataFrame(index = data.index, columns = ['Ticker1/Ticker2','Beta'])

    temp_df['Ticker1/Ticker2'] = to_correlate['Ticker1Returns']/to_correlate['Ticker2Returns']
    temp_df['Beta'] = to_correlate['Beta(1to2)']

    compare_beta = temp_df.tail(5)

    fig1 = go.Figure()
    fig1.add_trace(go.Scatter (x = compare_beta.index, y = compare_beta['Ticker1/Ticker2'], mode = 'lines', name = "Return1/Return2"))
    fig1.add_trace(go.Scatter (x = compare_beta.index, y = compare_beta['Beta'], mode = 'lines', name = f"Rolling {range} Beta of {return_type}-Day Returns"))

    # Layout with secondary axis
    fig1.update_layout(
        title=f"Comparing Beta to Return Ratio",
        xaxis=dict(title="Date"),
        yaxis=dict(title="Ticker1/Ticker2"),
        legend=dict(x=0.01, y=0.99, bordercolor="Black", borderwidth=0.5)
    )

    st.plotly_chart(fig1, use_container_width=True)



    if st.button("Back"):
        st.session_state.step = 1
        st.rerun()


#streamlit run "c:\Users\brown\Desktop\QuantTraining\CorrelationTool\correlationcodetorun.py"