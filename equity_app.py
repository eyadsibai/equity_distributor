import streamlit as st
import pandas as pd
import altair as alt

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Founder Equity Split Tool",
    page_icon="🍰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- HELPER FUNCTION FOR PIE CHART ---
def create_pie_chart(df):
    """Creates an Altair pie chart from a dataframe."""
    if 'Equity (%)' not in df.columns or 'Founder' not in df.columns:
        st.error("Dataframe for chart must contain 'Founder' and 'Equity (%)' columns.")
        return None
        
    base = alt.Chart(df).encode(
        theta=alt.Theta(field="Equity (%)", type="quantitative", stack=True),
        color=alt.Color(field="Founder", type="nominal", title="Founder"),
        tooltip=['Founder', 'Equity (%)']
    ).properties(
        title='Equity Distribution'
    )
    pie = base.mark_arc(outerRadius=120, innerRadius=30)
    text = base.mark_text(radius=160, size=14).encode(text="Founder")
    percentage = base.mark_text(radius=80, size=12).encode(
        text=alt.Text(field="Equity (%)", type="quantitative", format='.1f'),
        color=alt.value("white")
    )
    return pie + text + percentage

# --- FRAMEWORK IMPLEMENTATIONS ---

def show_equal_split():
    st.header("1. Equal Split Framework")
    st.markdown("Divides ownership equally. Best for teams where contributions, risk, and commitment are perceived as equal.")
    
    num_founders = st.slider("Number of Founders", 2, 10, 2)
    founder_names = [st.text_input(f"Founder {i+1} Name", f"Founder {i+1}", key=f'eq_name_{i}') for i in range(num_founders)]

    if st.button("Calculate Equal Split", key='equal_btn'):
        if any(name == "" for name in founder_names):
            st.error("Please provide names for all founders.")
        else:
            equity_per_founder = 100 / num_founders
            data = {'Founder': founder_names, 'Equity (%)': [equity_per_founder] * num_founders}
            df = pd.DataFrame(data)
            
            st.subheader("Results")
            st.dataframe(df.style.format({"Equity (%)": "{:.2f}%"}))
            
            chart = create_pie_chart(df)
            st.altair_chart(chart, use_container_width=True)

def show_unequal_split():
    st.header("2. Unequal Split (Weighted Calculator)")
    st.markdown("This model assigns equity based on weighted contributions. We've **enhanced this model to include a Commitment Level multiplier**.")
    st.info("💡 **How it works:** First, a score is calculated based on Idea, Capital, etc. Then, that score is multiplied by a Commitment weight (e.g., Full-Time = 1.0x, Part-Time = 0.5x). This heavily rewards full-time focus.")

    COMMITMENT_MULTIPLIER = {
        "Full-Time (1.0x)": 1.0,
        "Part-Time (>20hrs/wk) (0.5x)": 0.5,
        "Advisor (<10hrs/wk) (0.1x)": 0.1,
        "Passive (0.0x)": 0.0
    }
    
    with st.expander("Step 1: Define Contribution Weights", expanded=True):
        # ... (code for weights remains the same)
        st.info("Adjust these weights to reflect your startup's priorities. The total must be 100%.")
        
        col1, col2, col3, col4 = st.columns(4)
        w_idea = col1.slider("Idea & IP (%)", 0, 100, 20, key='w1')
        w_capital = col2.slider("Capital Invested (%)", 0, 100, 30, key='w2')
        w_expertise = col3.slider("Experience & Expertise (%)", 0, 100, 25, key='w3')
        w_commitment = col4.slider("Execution Role (%)", 0, 100, 25, key='w4')
        
        total_weight = w_idea + w_capital + w_expertise + w_commitment
        if total_weight != 100:
            st.error(f"Total weight must be 100%. Current total is {total_weight}%. Please adjust the sliders.")
            st.stop()

    num_founders = st.slider("Number of Founders", 2, 10, 2, key='unequal_founders')
    
    st.markdown("---")
    st.subheader("Step 2: Enter Founder Contributions")
    
    founders_data = []
    total_capital = 0
    
    cols = st.columns(num_founders)
    for i in range(num_founders):
        with cols[i]:
            st.markdown(f"**Founder {i+1}**")
            name = st.text_input("Name", f"Founder {i+1}", key=f'name_{i}')
            commitment_level = st.selectbox("Commitment Level", options=list(COMMITMENT_MULTIPLIER.keys()), key=f'commit_level_{i}')
            idea = st.slider("Idea Contribution (1-10)", 1, 10, 5, key=f'idea_{i}')
            capital = st.number_input("Capital Invested ($)", min_value=0, value=1000, key=f'capital_{i}')
            expertise = st.slider("Expertise/Experience (1-10)", 1, 10, 5, key=f'exp_{i}')
            execution = st.slider("Execution Role (1-10)", 1, 10, 8, key=f'exec_{i}', help="Rate the expected long-term execution and role importance.")
            
            founders_data.append({'name': name, 'idea': idea, 'capital': capital, 'expertise': expertise, 'execution': execution, 'commitment_level': commitment_level})
            total_capital += capital

    if st.button("Calculate Weighted Split", key='unequal_btn'):
        scores = []
        for founder in founders_data:
            capital_score = (founder['capital'] / total_capital * 10) if total_capital > 0 else 0
            
            base_score = (founder['idea'] * w_idea / 100) + \
                         (capital_score * w_capital / 100) + \
                         (founder['expertise'] * w_expertise / 100) + \
                         (founder['execution'] * w_commitment / 100)
            
            multiplier = COMMITMENT_MULTIPLIER[founder['commitment_level']]
            adjusted_score = base_score * multiplier
            
            scores.append({
                'Founder': founder['name'], 
                'Commitment': founder['commitment_level'],
                'Base Score': base_score,
                'Adjusted Score': adjusted_score
            })
    
        df_scores = pd.DataFrame(scores)
        total_score = df_scores['Adjusted Score'].sum()
        
        if total_score == 0:
            st.error("Cannot calculate split with zero total score. Please adjust contributions.")
        else:
            df_scores['Equity (%)'] = (df_scores['Adjusted Score'] / total_score) * 100
            
            st.subheader("Results")
            st.dataframe(df_scores.style.format({
                "Base Score": "{:.2f}", 
                "Adjusted Score": "{:.2f}", 
                "Equity (%)": "{:.2f}%"
            }))
            
            chart = create_pie_chart(df_scores[['Founder', 'Equity (%)']])
            st.altair_chart(chart, use_container_width=True)

def show_slicing_pie():
    st.header("3. Slicing Pie Model (Dynamic)")
    # ... (code for this function remains the same as before)
    st.markdown("This dynamic model allocates equity based on the **at-risk value** of contributions. It's a snapshot in time—the pie changes as more contributions are made.")
    
    with st.expander("Configure Slicing Pie Multipliers", expanded=True):
        st.info("These multipliers determine the value of non-cash vs. cash contributions. A 2x multiplier for cash is standard, as cash is more valuable.")
        col1, col2 = st.columns(2)
        time_multiplier = col1.number_input("Time Multiplier", min_value=1.0, value=1.0, step=0.5)
        cash_multiplier = col2.number_input("Cash Multiplier", min_value=1.0, value=2.0, step=0.5)

    num_founders = st.slider("Number of Founders", 2, 10, 2, key='pie_founders')
    st.markdown("---")
    st.subheader("Enter Founder Contributions (Snapshot)")
    
    founders_data = []
    cols = st.columns(num_founders)
    for i in range(num_founders):
        with cols[i]:
            name = st.text_input("Name", f"Founder {i+1}", key=f'pie_name_{i}')
            hours = st.number_input("Hours Worked", min_value=0, value=500, key=f'pie_hours_{i}')
            salary = st.number_input("Fair Market Salary ($/hr)", min_value=0, value=50, key=f'pie_salary_{i}', help="What you would be paid for this work at an established company.")
            cash = st.number_input("Cash Invested ($)", min_value=0, value=1000, key=f'pie_cash_{i}')
            founders_data.append({'name': name, 'hours': hours, 'salary': salary, 'cash': cash})

    if st.button("Calculate Slices", key='pie_btn'):
        results = []
        total_slices = 0
        for founder in founders_data:
            time_value = founder['hours'] * founder['salary']
            time_slices = time_value * time_multiplier
            cash_slices = founder['cash'] * cash_multiplier
            founder_total_slices = time_slices + cash_slices
            total_slices += founder_total_slices
            
            results.append({
                'Founder': founder['name'],
                'Time Value ($)': time_value,
                'Cash Value ($)': founder['cash'],
                'Total Slices': founder_total_slices
            })
            
        if total_slices == 0:
            st.error("Cannot calculate split with zero total slices. Please add contributions.")
        else:
            df_results = pd.DataFrame(results)
            df_results['Equity (%)'] = (df_results['Total Slices'] / total_slices) * 100
            
            st.subheader("Results")
            st.dataframe(df_results.style.format({
                "Time Value ($)": "${:,.0f}",
                "Cash Value ($)": "${:,.0f}",
                "Total Slices": "{:,.0f}",
                "Equity (%)": "{:.2f}%"
            }))

            chart = create_pie_chart(df_results[['Founder', 'Equity (%)']])
            st.altair_chart(chart, use_container_width=True)

def show_hybrid_model():
    st.header("4. Hybrid Model (Base + Performance)")
    # ... (code for this function remains the same as before)
    st.markdown("This model combines a fixed initial split (Base Equity) with a pool of equity that is earned by achieving specific milestones (Performance Equity).")

    st.subheader("Step 1: Define Equity Pools")
    base_equity_pct = st.slider("Base Equity Pool (%)", 0, 100, 80)
    performance_equity_pct = 100 - base_equity_pct
    st.metric("Performance Equity Pool", f"{performance_equity_pct:.0f}%")

    st.markdown("---")
    st.subheader("Step 2: Allocate Base Equity")
    st.write(f"Distribute the **{base_equity_pct}%** base equity among founders. The percentages below are relative to this base pool.")
    
    num_founders = st.slider("Number of Founders", 2, 10, 2, key='hybrid_founders')
    founder_names = [st.text_input(f"Founder {i+1} Name", f"Founder {i+1}", key=f'hybrid_name_{i}') for i in range(num_founders)]
    
    base_allocations = []
    cols = st.columns(num_founders)
    for i, name in enumerate(founder_names):
        with cols[i]:
            alloc = st.number_input(f"'{name}' Base Share (%)", 0, 100, int(100/num_founders), key=f'hybrid_alloc_{i}')
            base_allocations.append(alloc)
            
    if sum(base_allocations) != 100:
        st.error(f"The shares of the base pool must sum to 100%. Current sum is {sum(base_allocations)}%.")
        st.stop()
        
    initial_equity = {name: (alloc / 100) * base_equity_pct for name, alloc in zip(founder_names, base_allocations)}
    
    st.markdown("---")
    st.subheader("Step 3: Plan Performance Milestones")
    st.write(f"Define milestones that will unlock the **{performance_equity_pct}%** performance pool.")
    
    num_milestones = st.number_input("Number of Milestones", 1, 10, 2)
    milestones = []
    
    for i in range(num_milestones):
        st.markdown(f"**Milestone {i+1}**")
        col1, col2 = st.columns([3, 1])
        m_name = col1.text_input("Milestone Description", f"Launch MVP", key=f'm_name_{i}')
        m_equity = col2.number_input("Equity Unlocked (%)", 0, performance_equity_pct, int(performance_equity_pct/num_milestones), key=f'm_equity_{i}', help=f"Portion of the {performance_equity_pct}% performance pool.")
        
        st.write("*How is this milestone's equity distributed upon achievement?*")
        m_cols = st.columns(num_founders)
        m_allocations = []
        for j, name in enumerate(founder_names):
            with m_cols[j]:
                m_alloc = st.number_input(f"'{name}' Share", 0, 100, int(100/num_founders), key=f'm_alloc_{i}_{j}')
                m_allocations.append(m_alloc)
        
        if sum(m_allocations) != 100:
             st.error(f"Shares for Milestone {i+1} must sum to 100%. Current sum is {sum(m_allocations)}%.")
             st.stop()
        
        milestones.append({'name': m_name, 'equity': m_equity, 'allocations': m_allocations})
        
    st.markdown("---")
    st.subheader("Step 4: Simulate Final Equity")
    achieved_milestones = st.multiselect(
        "Select achieved milestones to simulate the final equity split:",
        [m['name'] for m in milestones]
    )

    if st.button("Simulate Final Split"):
        final_equity = initial_equity.copy()
        
        for m in milestones:
            if m['name'] in achieved_milestones:
                for i, name in enumerate(founder_names):
                    additional_equity = (m['equity'] / 100) * (m['allocations'][i] / 100) * 100
                    final_equity[name] += additional_equity
        
        df_initial = pd.DataFrame(list(initial_equity.items()), columns=['Founder', 'Base Equity (%)'])
        df_final = pd.DataFrame(list(final_equity.items()), columns=['Founder', 'Simulated Final Equity (%)'])
        df_merged = pd.merge(df_initial, df_final, on='Founder')

        st.subheader("Simulation Results")
        st.dataframe(df_merged.style.format({
            "Base Equity (%)": "{:.2f}%",
            "Simulated Final Equity (%)": "{:.2f}%"
        }))
        
        df_chart = df_merged[['Founder', 'Simulated Final Equity (%)']].rename(columns={'Simulated Final Equity (%)': 'Equity (%)'})
        chart = create_pie_chart(df_chart)
        st.altair_chart(chart, use_container_width=True)

def show_slider_shape_model():
    st.header("5. Shape-Based Model (Sliders)")
    # ... (code for this function remains the same as before)
    st.markdown(
        "This is a 'softer,' more conversational model for negotiating equity. Instead of using weights or money, "
        "you visually assign contribution levels (the 'size' of the shape) for each founder across different key areas of the business."
    )

    st.subheader("Step 1: Define Contribution Areas")
    default_areas = "Idea\nBusiness\nDomain Expertise\nTechnology\nOperations\nSales & Marketing"
    areas_text = st.text_area(
        "Enter the key contribution areas for your startup (one per line).",
        value=default_areas,
        height=150
    )
    contribution_areas = [area.strip() for area in areas_text.strip().split('\n') if area.strip()]

    st.subheader("Step 2: Assign Contribution Levels")
    num_founders = st.slider("Number of Founders", 2, 10, 2, key='shape_founders')
    founder_names = [st.text_input(f"Founder {i+1} Name", f"Founder {i+1}", key=f'shape_name_{i}') for i in range(num_founders)]
    
    st.markdown("---")
    
    founder_scores = {name: 0 for name in founder_names}

    for area in contribution_areas:
        st.markdown(f"#### Area: **{area}**")
        st.write("On a scale of 0-10, what is each founder's relative contribution in this area?")
        cols = st.columns(num_founders)
        area_scores = []
        for i, name in enumerate(founder_names):
            with cols[i]:
                score = st.slider(name, 0, 10, 5, key=f'shape_{area}_{name}')
                area_scores.append(score)
        
        for i, name in enumerate(founder_names):
            founder_scores[name] += area_scores[i]

    st.markdown("---")

    if st.button("Calculate Shape-Based Split", key='shape_btn'):
        if not all(founder_names):
            st.error("Please provide names for all founders.")
        else:
            total_score = sum(founder_scores.values())
            
            if total_score == 0:
                st.warning("All contributions are zero. Cannot calculate split.")
            else:
                data = []
                for name, score in founder_scores.items():
                    equity = (score / total_score) * 100 if total_score > 0 else 0
                    data.append({"Founder": name, "Total Points": score, "Equity (%)": equity})
                
                df = pd.DataFrame(data)
                st.subheader("Results")
                st.dataframe(df.style.format({"Total Points": "{:,.0f}", "Equity (%)": "{:.2f}%"}))
                bar_chart_data = df.set_index('Founder')[['Total Points']]
                st.bar_chart(bar_chart_data)
                
                if not df.empty:
                    pie_chart = create_pie_chart(df)
                    st.altair_chart(pie_chart, use_container_width=True)

def show_visual_shape_model():
    st.header("6. Visual Shape Model (with Icons)")
    st.markdown(
        "This model is identical to the slider-based shape model, but uses **clickable icons** instead of sliders. "
        "This can make the contribution discussion more intuitive and visual."
    )

    SHAPE_MAP = {
        "⚪️ None": 0,
        "⚫️ Small": 3,
        "🔵 Medium": 6,
        "🟢 Large": 10
    }

    st.subheader("Step 1: Define Contribution Areas")
    default_areas = "Idea\nBusiness\nDomain Expertise\nTechnology\nOperations\nSales & Marketing"
    areas_text = st.text_area(
        "Enter the key contribution areas for your startup (one per line).",
        value=default_areas,
        height=150,
        key='visual_areas'
    )
    contribution_areas = [area.strip() for area in areas_text.strip().split('\n') if area.strip()]

    st.subheader("Step 2: Assign Contribution Shapes")
    num_founders = st.slider("Number of Founders", 2, 10, 2, key='visual_founders')
    founder_names = [st.text_input(f"Founder {i+1} Name", f"Founder {i+1}", key=f'visual_name_{i}') for i in range(num_founders)]
    
    st.markdown("---")
    
    founder_scores = {name: 0 for name in founder_names}

    for area in contribution_areas:
        st.markdown(f"#### Area: **{area}**")
        cols = st.columns(num_founders)
        for i, name in enumerate(founder_names):
            with cols[i]:
                shape_selection = st.radio(
                    f"{name}'s Contribution", 
                    options=list(SHAPE_MAP.keys()), 
                    key=f'visual_{area}_{name}',
                    horizontal=True
                )
                founder_scores[name] += SHAPE_MAP[shape_selection]

    st.markdown("---")

    if st.button("Calculate Visual Split", key='visual_btn'):
        if not all(founder_names):
            st.error("Please provide names for all founders.")
        else:
            total_score = sum(founder_scores.values())
            
            if total_score == 0:
                st.warning("All contributions are zero. Cannot calculate split.")
            else:
                data = []
                for name, score in founder_scores.items():
                    equity = (score / total_score) * 100 if total_score > 0 else 0
                    data.append({"Founder": name, "Total Points": score, "Equity (%)": equity})
                
                df = pd.DataFrame(data)
                st.subheader("Results")
                st.dataframe(df.style.format({"Total Points": "{:,.0f}", "Equity (%)": "{:.2f}%"}))
                bar_chart_data = df.set_index('Founder')[['Total Points']]
                st.bar_chart(bar_chart_data)

                if not df.empty:
                    pie_chart = create_pie_chart(df)
                    st.altair_chart(pie_chart, use_container_width=True)

# --- MAIN APP LAYOUT ---
st.title("🚀 Founder Equity Split Calculator")
st.markdown("A tool to model and discuss different equity distribution frameworks for your startup.")
st.markdown("---")

st.sidebar.title("Navigation")
st.sidebar.image("https://emojicdn.b-cdn.net/emojicons/png/512/rocket/rocket_1f680.png", width=100)
framework = st.sidebar.radio(
    "Choose a Framework:",
    (
        "Equal Split", 
        "Unequal Split (Weighted Calculator)", 
        "Slicing Pie Model (Dynamic)", 
        "Hybrid Model (Base + Performance)",
        "Shape-Based Model (Sliders)",
        "Visual Shape Model (with Icons)"
    )
)

st.sidebar.markdown("---")
st.sidebar.info(
    "**Disclaimer:** This tool is for educational and discussion purposes only. "
    "It is not a substitute for professional legal or financial advice. "
    "Always consult with a lawyer to formalize your equity agreements."
)


if framework == "Equal Split":
    show_equal_split()
elif framework == "Unequal Split (Weighted Calculator)":
    show_unequal_split()
elif framework == "Slicing Pie Model (Dynamic)":
    show_slicing_pie()
elif framework == "Hybrid Model (Base + Performance)":
    show_hybrid_model()
elif framework == "Shape-Based Model (Sliders)":
    show_slider_shape_model()
elif framework == "Visual Shape Model (with Icons)":
    show_visual_shape_model()
