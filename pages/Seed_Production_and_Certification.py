
# pages/1_Seed_Production_and_Certification.py

import streamlit as st
import pandas as pd
import plotly.express as px

from agritracex_utils import (
    get_data,
    find_col,
    numbers,
    dates,
    unique_count,
    global_filters,
    page_heading,
    show_kpis,
    show_chart,
    show_explanation
)


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Seed Production | AgriTraceX",
    page_icon="🌱",
    layout="wide"
)


# ============================================================
# 2. LOAD DATA AND APPLY GLOBAL FILTERS
# ============================================================

df = get_data()

if df is None or df.empty:
    st.error(
        "No seed production dataset is available. "
        "Please check your CSV file in the data folder."
    )
    st.stop()

data = global_filters(df, "production")

if data.empty:
    st.warning(
        "No records match the selected filters. "
        "Adjust the filters in the sidebar."
    )
    st.stop()


# ============================================================
# 3. PAGE HEADER
# ============================================================

page_heading(
    "AgriTraceX | Seed Systems",
    "Seed Production & Certification",
    "Explore seed batch origins, crop varieties, production "
    "quantities, germination performance, production locations "
    "and certification records."
)


# ============================================================
# 4. IDENTIFY DATASET COLUMNS
# ============================================================

batch = find_col(data, "batch_id")
crop = find_col(data, "crop_type")
variety = find_col(data, "variety_name")
category = find_col(data, "seed_category")

quantity = find_col(data, "initial_quantity_kg")
germination = find_col(data, "germination_rate")

certification = find_col(data, "certification_status")
certification_number = find_col(data, "certification_number")

production_date = find_col(data, "production_date")
production_location = find_col(data, "production_location")

producer_id = find_col(data, "producer_id")
producer_name = find_col(data, "producer_name")


# ============================================================
# 5. LOCAL HELPER FUNCTIONS
# ============================================================

def clean_category(column):
    """Prepare categorical values for charts."""

    if not column:
        return None

    values = (
        data[column]
        .astype("string")
        .fillna("Not recorded")
        .str.strip()
        .replace("", "Not recorded")
    )

    return values


def numeric_values(column):
    """Convert a selected dataset column into numeric values."""

    if not column:
        return pd.Series(dtype="float64")

    return numbers(data, column).dropna()


def completeness(column):
    """Calculate the percentage of populated values in a field."""

    if not column:
        return 0

    values = data[column]

    populated = (
        values.notna()
        & values.astype(str).str.strip().ne("")
    )

    return populated.mean() * 100 if len(data) else 0


def show_missing_chart(columns, title):
    """Display missing and populated information for selected fields."""

    rows = []

    for label, column in columns:
        if column:
            populated = completeness(column)

            rows.append({
                "Field": label,
                "Populated": round(populated, 1),
                "Missing": round(100 - populated, 1)
            })

    if rows:
        chart_data = pd.DataFrame(rows)

        chart_data = chart_data.melt(
            id_vars="Field",
            value_vars=["Populated", "Missing"],
            var_name="Data status",
            value_name="Percentage"
        )

        show_chart(
            px.bar(
                chart_data,
                x="Field",
                y="Percentage",
                color="Data status",
                barmode="stack",
                title=title,
                range_y=[0, 100],
                text_auto=".1f"
            )
        )


# ============================================================
# 6. CALCULATE PRODUCTION STATISTICS
# ============================================================

total_records = len(data)

total_batches = unique_count(data, batch)

total_quantity = (
    numeric_values(quantity).sum()
    if quantity else 0
)

average_germination = (
    numeric_values(germination).mean()
    if germination else None
)

unique_crops = unique_count(data, crop)

unique_varieties = unique_count(data, variety)

unique_producers = unique_count(data, producer_id)

unique_locations = unique_count(data, production_location)


# ============================================================
# 7. KEY PERFORMANCE INDICATORS
# ============================================================

show_kpis([
    (
        "Seed records",
        f"{total_records:,}",
        "Production records in the selected view"
    ),
    (
        "Unique batches",
        f"{total_batches:,}",
        "Distinct recorded seed batch identifiers"
    ),
    (
        "Initial seed quantity",
        f"{total_quantity:,.1f} kg",
        "Total recorded initial seed quantity"
    ),
    (
        "Average germination",
        (
            f"{average_germination:.1f}%"
            if pd.notna(average_germination)
            else "Not available"
        ),
        "Mean of available germination values"
    )
])


st.divider()


# ============================================================
# 8. PRODUCTION DIVERSITY
# ============================================================

st.subheader("Production diversity")

st.caption(
    "Understand the range of crops, varieties and seed categories "
    "represented in the seed production dataset."
)

col1, col2 = st.columns(2)


# Crop distribution

with col1:

    st.markdown("#### Seed records by crop")

    if crop:

        chart_data = clean_category(crop).value_counts().reset_index()

        chart_data.columns = ["Crop type", "Records"]

        show_chart(
            px.bar(
                chart_data,
                x="Crop type",
                y="Records",
                color="Crop type",
                title="Crop representation",
                text="Records"
            )
        )

        st.caption(
            "Identifies the crops most frequently represented "
            "in the production records."
        )

    else:
        st.info("Crop information is unavailable.")


# Seed category distribution

with col2:

    st.markdown("#### Seed category distribution")

    if category:

        chart_data = clean_category(category).value_counts().reset_index()

        chart_data.columns = ["Seed category", "Records"]

        show_chart(
            px.pie(
                chart_data,
                names="Seed category",
                values="Records",
                hole=0.48,
                title="Distribution of seed categories"
            )
        )

        st.caption(
            "Shows how recorded seed batches are distributed "
            "across seed categories."
        )

    else:
        st.info("Seed category information is unavailable.")


# ============================================================
# 9. VARIETY-LEVEL ANALYSIS
# ============================================================

st.divider()

st.subheader("Crop variety analysis")

st.caption(
    "Examine the varieties represented in the dataset and "
    "their contribution to recorded seed production."
)

col1, col2 = st.columns(2)


with col1:

    st.markdown("#### Most represented seed varieties")

    if variety:

        variety_values = clean_category(variety)

        variety_data = (
            variety_values
            .value_counts()
            .head(15)
            .reset_index()
        )

        variety_data.columns = ["Variety", "Records"]

        show_chart(
            px.bar(
                variety_data,
                x="Records",
                y="Variety",
                orientation="h",
                color="Records",
                title="Top 15 recorded varieties"
            ).update_layout(
                yaxis={"categoryorder": "total ascending"}
            )
        )

        st.caption(
            "Highlights varieties with the highest number "
            "of production records."
        )

    else:
        st.info("Variety information is unavailable.")


with col2:

    st.markdown("#### Seed quantity by crop")

    if crop and quantity:

        quantity_data = data[[crop]].copy()

        quantity_data["Quantity (kg)"] = numbers(data, quantity)

        quantity_data["Crop"] = clean_category(crop)

        quantity_data = quantity_data.dropna(
            subset=["Quantity (kg)"]
        )

        if not quantity_data.empty:

            crop_quantity = (
                quantity_data
                .groupby("Crop", as_index=False)["Quantity (kg)"]
                .sum()
                .sort_values("Quantity (kg)", ascending=False)
            )

            show_chart(
                px.bar(
                    crop_quantity,
                    x="Crop",
                    y="Quantity (kg)",
                    color="Crop",
                    title="Recorded initial quantity by crop"
                )
            )

            st.caption(
                "Compares the recorded initial seed quantity "
                "across different crops."
            )

        else:
            st.info("No usable seed quantity values are available.")

    else:
        st.info("Crop or quantity information is unavailable.")


# ============================================================
# 10. PRODUCTION GEOGRAPHY
# ============================================================

st.divider()

st.subheader("Seed production geography")

st.caption(
    "Explore the locations and producers associated with "
    "seed production records."
)

col1, col2 = st.columns(2)


with col1:

    st.markdown("#### Production records by location")

    if production_location:

        location_data = (
            clean_category(production_location)
            .value_counts()
            .head(15)
            .reset_index()
        )

        location_data.columns = ["Production location", "Records"]

        show_chart(
            px.bar(
                location_data,
                x="Records",
                y="Production location",
                orientation="h",
                color="Records",
                title="Top 15 production locations"
            ).update_layout(
                yaxis={"categoryorder": "total ascending"}
            )
        )

        st.caption(
            "Shows the geographical representation of "
            "seed production records."
        )

    else:
        st.info("Production location information is unavailable.")


with col2:

    st.markdown("#### Producer representation")

    if producer_name:

        producer_data = (
            clean_category(producer_name)
            .value_counts()
            .head(15)
            .reset_index()
        )

        producer_data.columns = ["Producer", "Records"]

        show_chart(
            px.bar(
                producer_data,
                x="Records",
                y="Producer",
                orientation="h",
                color="Records",
                title="Top 15 recorded seed producers"
            ).update_layout(
                yaxis={"categoryorder": "total ascending"}
            )
        )

        st.caption(
            "Shows which producers are most represented "
            "in the selected production records."
        )

    else:
        st.info("Producer name information is unavailable.")


# ============================================================
# 11. GERMINATION PERFORMANCE
# ============================================================

st.divider()

st.subheader("Seed germination performance")

st.caption(
    "Examine recorded germination rates as an indicator "
    "of seed quality performance."
)

if germination:

    germination_values = numeric_values(germination)

    if not germination_values.empty:

        valid_germination = germination_values[
            germination_values.between(0, 100)
        ]

        invalid_germination = germination_values[
            ~germination_values.between(0, 100)
        ]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Available germination values",
            f"{len(germination_values):,}"
        )

        col2.metric(
            "Within 0–100 range",
            f"{len(valid_germination):,}"
        )

        col3.metric(
            "Outside 0–100 range",
            f"{len(invalid_germination):,}"
        )

        left, right = st.columns(2)

        with left:

            st.markdown("#### Germination rate distribution")

            if not valid_germination.empty:

                germination_data = pd.DataFrame({
                    "Germination rate (%)": valid_germination
                })

                show_chart(
                    px.histogram(
                        germination_data,
                        x="Germination rate (%)",
                        nbins=15,
                        title="Distribution of recorded germination rates"
                    )
                )

                st.caption(
                    "Shows how frequently different germination "
                    "rates occur in the dataset."
                )

            else:
                st.info("No germination values fall within the 0–100 range.")

        with right:

            st.markdown("#### Germination by crop")

            if crop:

                germination_data = data[[crop]].copy()

                germination_data["Germination rate (%)"] = numbers(
                    data, germination
                )

                germination_data["Crop"] = clean_category(crop)

                germination_data = germination_data.dropna(
                    subset=["Germination rate (%)"]
                )

                germination_data = germination_data[
                    germination_data["Germination rate (%)"].between(0, 100)
                ]

                if not germination_data.empty:

                    crop_germination = (
                        germination_data
                        .groupby("Crop", as_index=False)
                        ["Germination rate (%)"]
                        .mean()
                        .sort_values(
                            "Germination rate (%)",
                            ascending=False
                        )
                    )

                    show_chart(
                        px.bar(
                            crop_germination,
                            x="Crop",
                            y="Germination rate (%)",
                            color="Crop",
                            title="Average recorded germination by crop"
                        )
                    )

                    st.caption(
                        "Compares the average recorded germination "
                        "rate across crops."
                    )

                else:
                    st.info(
                        "No valid crop-level germination values are available."
                    )

            else:
                st.info("Crop information is unavailable.")

        if len(invalid_germination) > 0:

            with st.expander("Inspect germination values outside 0–100"):

                st.warning(
                    "Some recorded germination values fall outside "
                    "the expected percentage range. Review these records."
                )

                invalid_rows = data.loc[
                    germination_values.index
                    .intersection(invalid_germination.index)
                ]

                display_columns = [
                    c for c in [batch, crop, variety, germination]
                    if c
                ]

                st.dataframe(
                    invalid_rows[display_columns],
                    use_container_width=True,
                    hide_index=True
                )

    else:
        st.info("No numeric germination values are available.")

else:
    st.info("The dataset does not contain a germination-rate field.")


# ============================================================
# 12. CERTIFICATION MONITORING
# ============================================================

st.divider()

st.subheader("Seed certification monitoring")

st.caption(
    "Review certification information recorded against "
    "the seed production batches."
)

col1, col2 = st.columns(2)


with col1:

    st.markdown("#### Recorded certification status")

    if certification:

        certification_data = (
            clean_category(certification)
            .value_counts()
            .reset_index()
        )

        certification_data.columns = [
            "Certification status",
            "Records"
        ]

        show_chart(
            px.bar(
                certification_data,
                x="Certification status",
                y="Records",
                color="Certification status",
                title="Distribution of recorded certification labels",
                text="Records"
            )
        )

        st.caption(
            "Displays the certification labels recorded in the CSV. "
            "A status label is not an independent certification audit."
        )

    else:
        st.info("Certification status information is unavailable.")


with col2:

    st.markdown("#### Certification number coverage")

    if certification_number:

        coverage_data = pd.DataFrame({
            "Information": [
                "Certification number recorded",
                "Certification number missing"
            ],
            "Records": [
                int(
                    data[certification_number]
                    .astype(str)
                    .str.strip()
                    .replace("nan", "")
                    .ne("")
                    .sum()
                ),
                int(
                    (
                        data[certification_number].isna()
                        | data[certification_number]
                        .astype(str).str.strip().eq("")
                    ).sum()
                )
            ]
        })

        show_chart(
            px.pie(
                coverage_data,
                names="Information",
                values="Records",
                hole=0.48,
                title="Certification reference coverage"
            )
        )

        st.caption(
            "Measures whether a certification reference has been "
            "entered in the production dataset."
        )

    else:
        st.info("Certification number field is unavailable.")


# ============================================================
# 13. PRODUCTION TIMELINE
# ============================================================

st.divider()

st.subheader("Production timeline")

st.caption(
    "Understand how recorded seed production quantities "
    "are distributed over time."
)

if production_date and quantity:

    timeline = data.copy()

    timeline["_production_date"] = dates(
        timeline,
        production_date
    )

    timeline["_quantity"] = numbers(
        timeline,
        quantity
    )

    timeline = timeline.dropna(
        subset=["_production_date", "_quantity"]
    )

    if not timeline.empty:

        timeline["_month"] = (
            timeline["_production_date"]
            .dt.to_period("M")
            .astype(str)
        )

        monthly = (
            timeline
            .groupby("_month", as_index=False)["_quantity"]
            .sum()
        )

        show_chart(
            px.line(
                monthly,
                x="_month",
                y="_quantity",
                markers=True,
                title="Recorded initial seed quantity by production month",
                labels={
                    "_month": "Production month",
                    "_quantity": "Initial quantity (kg)"
                }
            )
        )

        st.caption(
            "Monthly totals are calculated using recorded production "
            "dates and initial seed quantities."
        )

        with st.expander("View monthly production summary"):

            monthly_display = monthly.rename(
                columns={
                    "_month": "Production month",
                    "_quantity": "Initial quantity (kg)"
                }
            )

            st.dataframe(
                monthly_display,
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info(
            "No valid production dates and quantities "
            "are available for the timeline."
        )

else:
    st.info(
        "Both production date and initial quantity fields "
        "are required for this analysis."
    )


# ============================================================
# 14. PRODUCTION DATA COMPLETENESS
# ============================================================

st.divider()

st.subheader("Production information completeness")

st.caption(
    "Assess whether essential production and certification "
    "information is available for each seed record."
)

show_missing_chart(
    [
        ("Batch ID", batch),
        ("Crop type", crop),
        ("Variety", variety),
        ("Seed category", category),
        ("Producer", producer_name),
        ("Production location", production_location),
        ("Production date", production_date),
        ("Initial quantity", quantity),
        ("Germination rate", germination),
        ("Certification number", certification_number),
        ("Certification status", certification)
    ],
    "Availability of essential production information"
)


# ============================================================
# 15. PRODUCTION REGISTER
# ============================================================

st.divider()

st.subheader("Seed production register")

st.caption(
    "Inspect the production records used to generate the "
    "statistics and visualisations on this page."
)

register_columns = [
    batch,
    crop,
    variety,
    category,
    producer_id,
    producer_name,
    production_location,
    production_date,
    quantity,
    germination,
    certification_number,
    certification
]

register_columns = list(dict.fromkeys([
    c for c in register_columns if c
]))

if register_columns:

    register = data[register_columns].copy()

    st.dataframe(
        register,
        use_container_width=True,
        hide_index=True
    )

    csv_data = register.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download production register (CSV)",
        data=csv_data,
        file_name="AgriTraceX_Seed_Production_Register.csv",
        mime="text/csv",
        use_container_width=False
    )

else:
    st.info("No production register fields were found.")


# ============================================================
# 16. DATA INTERPRETATION AND BLOCKCHAIN FOUNDATION
# ============================================================

show_explanation(
    "Seed production and certification",

    "This module establishes the production identity of seed batches "
    "through crop type, variety, seed category, producer, production "
    "location, production date and initial quantity.",

    "Germination and certification information provide additional "
    "quality and compliance context. Missing or inconsistent batch "
    "information can make it difficult to connect production records "
    "with later seed transfers.",

    "A well-structured production register provides the foundation "
    "for seed traceability. A future Cardano integration can reference "
    "a validated batch identifier and record relevant production-event "
    "metadata, while protecting sensitive farmer and business data."
)


# ============================================================
# 17. PAGE FOOTER
# ============================================================

st.caption(
    "AgriTraceX | Seed Production & Certification | "
    "Statistics are calculated from the selected dataset records."
)
