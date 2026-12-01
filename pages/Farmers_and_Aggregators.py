
# pages/3_Farmers_and_Aggregators.py

import streamlit as st
import pandas as pd
import plotly.express as px

from agritracex_utils import (
    get_data,
    find_col,
    unique_count,
    global_filters,
    page_heading,
    show_kpis,
    show_chart,
    show_explanation,
    search_records
)


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Farmers & Aggregators | AgriTraceX",
    page_icon="👨‍🌾",
    layout="wide"
)


# ============================================================
# 2. LOAD AGRITRACEX DATASET
# ============================================================

df = get_data()

if df is None or df.empty:
    st.error(
        "No AgriTraceX records were found. "
        "Check that the CSV file is available in the data folder."
    )
    st.stop()

data = global_filters(df, "participants")

if data is None or data.empty:
    st.warning(
        "No records match the current filters. "
        "Adjust the dashboard filters to view participant data."
    )
    st.stop()


# ============================================================
# 3. PAGE HEADER
# ============================================================

page_heading(
    "AgriTraceX | Seed Value Chain",
    "Farmers & Aggregators",
    "Explore the farmers, seed producers, aggregators and other "
    "participants involved in seed production and distribution. "
    "Understand participant representation, locations, transaction "
    "activities and farmer-centred data governance."
)


# ============================================================
# 4. IDENTIFY PARTICIPANT AND TRANSACTION FIELDS
# ============================================================

farmer = find_col(
    data, "farmer_id", "farmer_code"
)

farmer_name = find_col(
    data, "farmer_name", "farmer_full_name"
)

farmer_location = find_col(
    data, "farmer_location", "farmer_village",
    "village", "farmer_county"
)

producer = find_col(
    data, "producer_id", "producer_code"
)

producer_name = find_col(
    data, "producer_name", "seed_company",
    "producer_organisation"
)

production_location = find_col(
    data, "production_location", "production_site"
)

aggregator = find_col(
    data, "aggregator_id", "aggregator_code"
)

aggregator_name = find_col(
    data, "aggregator_name", "aggregator_organisation"
)

channel = find_col(
    data, "distribution_channel", "distribution_method"
)

batch = find_col(
    data, "batch_id", "lot_no", "lot_number"
)

transaction = find_col(
    data, "transaction_id", "record_id"
)

sender = find_col(
    data, "sender_id", "sender"
)

receiver = find_col(
    data, "receiver_id", "receiver"
)

transaction_date = find_col(
    data, "transaction_date", "event_timestamp"
)

consent = find_col(
    data, "consent_approved",
    "consent_status", "farmer_consent"
)

governance = find_col(
    data, "governance_approved", "governance_status"
)

quality = find_col(
    data, "data_quality_approved", "data_quality_status"
)

# Additional fields useful for participant analysis.
crop = find_col(
    data, "crop_type", "crop"
)

variety = find_col(
    data, "variety_name", "variety"
)

dispatched = find_col(
    data, "quantity_dispatched_kg"
)

received = find_col(
    data, "quantity_received_kg"
)


# ============================================================
# 5. HELPER FUNCTIONS
# ============================================================

def clean_values(column):
    """Clean text values for consistent charting."""

    if not column:
        return None

    values = (
        data[column]
        .fillna("Not recorded")
        .astype(str)
        .str.strip()
    )

    return values.replace(
        ["", "nan", "None", "null"],
        "Not recorded"
    )


def populated_count(column):
    """Count genuinely populated values."""

    if not column:
        return 0

    values = data[column].astype("string").str.strip()

    missing = (
        values.isna()
        | values.str.casefold().isin(
            ["", "nan", "none", "null", "n/a", "na"]
        ).fillna(False)
    )

    return int((~missing).sum())


def positive_status_count(column):
    """Count explicitly positive status indicators."""

    if not column:
        return 0

    positive_values = [
        "yes",
        "true",
        "1",
        "approved",
        "verified",
        "valid",
        "passed",
        "complete",
        "completed",
        "consented"
    ]

    values = (
        data[column]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    return int(values.isin(positive_values).sum())


def status_chart(column, title, label):
    """Display a recorded status distribution."""

    if not column:
        st.info(f"The dataset does not contain a {label} field.")
        return

    values = clean_values(column)

    chart_data = (
        values.value_counts()
        .rename_axis(label)
        .reset_index(name="Records")
    )

    show_chart(
        px.pie(
            chart_data,
            names=label,
            values="Records",
            hole=0.45,
            title=title
        )
    )


def participant_chart(column, title, label, top_n=15):
    """Display participant representation."""

    if not column:
        st.info(f"The dataset does not contain a {label} field.")
        return

    values = clean_values(column)

    chart_data = (
        values.value_counts()
        .head(top_n)
        .rename_axis(label)
        .reset_index(name="Records")
    )

    show_chart(
        px.bar(
            chart_data,
            x="Records",
            y=label,
            orientation="h",
            color=label,
            title=title
        )
    )


def unique_participants(column):
    """Count distinct non-empty participant identifiers."""

    return unique_count(data, column) if column else 0


# ============================================================
# 6. PARTICIPANT OVERVIEW KPIs
# ============================================================

show_kpis([
    (
        "Unique farmers",
        f"{unique_participants(farmer):,}",
        "Distinct farmer identifiers"
    ),
    (
        "Unique producers",
        f"{unique_participants(producer):,}",
        "Distinct seed producer identifiers"
    ),
    (
        "Unique aggregators",
        f"{unique_participants(aggregator):,}",
        "Distinct aggregator identifiers"
    ),
    (
        "Farmer locations",
        f"{unique_participants(farmer_location):,}",
        "Distinct recorded farmer locations"
    )
])

st.divider()


# ============================================================
# 7. PARTICIPANT RECORD COVERAGE
# ============================================================

st.subheader("Participant Information Coverage")

coverage_fields = {
    "Farmer ID": farmer,
    "Farmer name": farmer_name,
    "Farmer location": farmer_location,
    "Producer ID": producer,
    "Producer name": producer_name,
    "Aggregator ID": aggregator,
    "Aggregator name": aggregator_name,
    "Distribution channel": channel
}

coverage_rows = []

for label, column in coverage_fields.items():

    if column:

        available = populated_count(column)

        coverage_rows.append({
            "Participant information": label,
            "Available records": available,
            "Missing records": len(data) - available,
            "Coverage (%)": round(
                available / len(data) * 100, 1
            )
        })

coverage_data = pd.DataFrame(coverage_rows)

if not coverage_data.empty:

    show_chart(
        px.bar(
            coverage_data,
            x="Participant information",
            y="Coverage (%)",
            color="Participant information",
            range_y=[0, 100],
            title="Availability of participant information"
        ),
        height=400
    )

    with st.expander("View participant information coverage"):
        st.dataframe(
            coverage_data,
            use_container_width=True,
            hide_index=True
        )

else:
    st.info("No recognised participant information fields were found.")

st.caption(
    "This section identifies whether farmer, producer and aggregator "
    "information is captured in the seed-system records."
)

st.divider()


# ============================================================
# 8. FARMER PARTICIPATION BY LOCATION
# ============================================================

st.subheader("Farmer Participation and Geographic Representation")

left, right = st.columns(2)

with left:

    st.markdown("**Farmer records by location**")

    if farmer_location:

        location_values = clean_values(farmer_location)

        location_data = (
            location_values.value_counts()
            .rename_axis("Farmer location")
            .reset_index(name="Records")
        )

        show_chart(
            px.bar(
                location_data,
                x="Farmer location",
                y="Records",
                color="Farmer location",
                title="Farmer records by location"
            )
        )

        st.caption(
            "Shows the number of records associated with each "
            "recorded farmer location."
        )

    else:
        st.info("Farmer location information is unavailable.")


with right:

    st.markdown("**Distinct farmers by location**")

    if farmer_location and farmer:

        location_farmer_data = data.copy()

        location_farmer_data["_location"] = clean_values(
            farmer_location
        )

        location_farmer_data["_farmer"] = (
            location_farmer_data[farmer]
            .astype("string")
            .str.strip()
        )

        location_farmer_data = location_farmer_data[
            location_farmer_data["_farmer"].notna()
            & (location_farmer_data["_farmer"] != "")
        ]

        location_summary = (
            location_farmer_data
            .groupby("_location")["_farmer"]
            .nunique()
            .reset_index()
        )

        location_summary.columns = [
            "Farmer location",
            "Unique farmers"
        ]

        show_chart(
            px.bar(
                location_summary,
                x="Farmer location",
                y="Unique farmers",
                color="Farmer location",
                title="Distinct farmers represented by location"
            )
        )

        st.caption(
            "Counts distinct farmer IDs within each location, "
            "rather than counting every transaction record."
        )

    else:
        st.info(
            "Both farmer ID and farmer location are needed "
            "for this analysis."
        )

st.divider()


# ============================================================
# 9. SEED PRODUCTION LOCATIONS
# ============================================================

st.subheader("Seed Production Geography")

if production_location:

    production_values = clean_values(production_location)

    production_data = (
        production_values.value_counts()
        .rename_axis("Production location")
        .reset_index(name="Records")
    )

    left, right = st.columns(2)

    with left:

        show_chart(
            px.pie(
                production_data,
                names="Production location",
                values="Records",
                hole=0.45,
                title="Seed records by production location"
            )
        )

    with right:

        show_chart(
            px.bar(
                production_data,
                x="Production location",
                y="Records",
                color="Production location",
                title="Production location representation"
            )
        )

    st.caption(
        "Shows where seed production records are represented. "
        "These are recorded locations, not necessarily verified "
        "geographic coordinates."
    )

else:

    st.info("Production location information is unavailable.")

st.divider()


# ============================================================
# 10. PRODUCER REPRESENTATION
# ============================================================

st.subheader("Seed Producer Representation")

left, right = st.columns(2)

with left:

    st.markdown("**Producer participation**")

    producer_chart_column = producer_name if producer_name else producer

    participant_chart(
        producer_chart_column,
        "Top 15 producers by recorded activity",
        "Producer",
        top_n=15
    )

    st.caption(
        "Ranks producers by the number of dataset records "
        "associated with them, not by total seed production volume."
    )


with right:

    st.markdown("**Crop and variety representation**")

    if producer and crop:

        producer_crop = data.copy()

        producer_crop["_producer"] = clean_values(producer)
        producer_crop["_crop"] = clean_values(crop)

        producer_crop = producer_crop[
            (producer_crop["_producer"] != "Not recorded")
            & (producer_crop["_crop"] != "Not recorded")
        ]

        producer_crop_summary = (
            producer_crop
            .groupby(["_producer", "_crop"])
            .size()
            .reset_index(name="Records")
        )

        producer_crop_summary.columns = [
            "Producer",
            "Crop",
            "Records"
        ]

        show_chart(
            px.bar(
                producer_crop_summary,
                x="Producer",
                y="Records",
                color="Crop",
                barmode="stack",
                title="Producer records by crop"
            )
        )

    else:

        participant_chart(
            crop,
            "Crop representation in seed records",
            "Crop",
            top_n=15
        )

st.divider()


# ============================================================
# 11. AGGREGATOR PARTICIPATION
# ============================================================

st.subheader("Aggregator Participation and Distribution Networks")

left, right = st.columns(2)

with left:

    st.markdown("**Records by aggregator**")

    aggregator_chart_column = (
        aggregator_name if aggregator_name else aggregator
    )

    participant_chart(
        aggregator_chart_column,
        "Aggregator representation",
        "Aggregator",
        top_n=20
    )

    st.caption(
        "Shows how aggregator organisations or identifiers "
        "are represented in the selected records."
    )


with right:

    st.markdown("**Distribution channel participation**")

    if channel:

        channel_values = clean_values(channel)

        channel_data = (
            channel_values.value_counts()
            .rename_axis("Distribution channel")
            .reset_index(name="Records")
        )

        show_chart(
            px.pie(
                channel_data,
                names="Distribution channel",
                values="Records",
                hole=0.45,
                title="Seed records by distribution channel"
            )
        )

    else:

        st.info("Distribution channel information is unavailable.")

st.divider()


# ============================================================
# 12. SEED TRANSACTION PARTICIPATION
# ============================================================

st.subheader("Participant Involvement in Seed Transactions")

left, right = st.columns(2)

with left:

    st.markdown("**Sender participation**")

    if sender:

        participant_chart(
            sender,
            "Top senders by transaction records",
            "Sender",
            top_n=15
        )

        st.caption(
            "Shows participant identifiers recorded as senders."
        )

    else:

        st.info("Sender information is unavailable.")


with right:

    st.markdown("**Receiver participation**")

    if receiver:

        participant_chart(
            receiver,
            "Top receivers by transaction records",
            "Receiver",
            top_n=15
        )

        st.caption(
            "Shows participant identifiers recorded as receivers."
        )

    else:

        st.info("Receiver information is unavailable.")

if transaction:

    st.metric(
        "Unique transaction references",
        f"{unique_participants(transaction):,}"
    )

st.divider()


# ============================================================
# 13. FARMER AND AGGREGATOR TRANSACTION QUANTITIES
# ============================================================

st.subheader("Seed Movement Participation")

if aggregator and (dispatched or received):

    quantity_data = data.copy()

    quantity_fields = []

    if dispatched:

        quantity_data["_dispatched"] = pd.to_numeric(
            quantity_data[dispatched]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("kg", "", case=False, regex=False)
            .str.strip(),
            errors="coerce"
        )

        quantity_fields.append(
            ("_dispatched", "Dispatched quantity (kg)")
        )

    if received:

        quantity_data["_received"] = pd.to_numeric(
            quantity_data[received]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("kg", "", case=False, regex=False)
            .str.strip(),
            errors="coerce"
        )

        quantity_fields.append(
            ("_received", "Received quantity (kg)")
        )

    if quantity_fields:

        quantity_data["_aggregator"] = clean_values(aggregator)

        quantity_summary = (
            quantity_data
            .groupby("_aggregator")[
                [field for field, label in quantity_fields]
            ]
            .sum(min_count=1)
            .reset_index()
        )

        quantity_summary = quantity_summary.rename(
            columns={"_aggregator": "Aggregator"}
        )

        quantity_long = quantity_summary.melt(
            id_vars="Aggregator",
            var_name="Quantity type",
            value_name="Quantity (kg)"
        )

        quantity_long["Quantity type"] = quantity_long[
            "Quantity type"
        ].map({
            "_dispatched": "Dispatched",
            "_received": "Received"
        })

        show_chart(
            px.bar(
                quantity_long,
                x="Aggregator",
                y="Quantity (kg)",
                color="Quantity type",
                barmode="group",
                title="Recorded seed quantities by aggregator"
            )
        )

        st.caption(
            "Summarises recorded dispatch and receipt quantities "
            "by aggregator. This is transaction activity, not a "
            "measure of unique farmers served."
        )

else:

    st.info(
        "Aggregator ID and dispatch or receipt quantity fields "
        "are needed for this analysis."
    )

st.divider()


# ============================================================
# 14. FARMER DATA GOVERNANCE INDICATORS
# ============================================================

st.subheader("Farmer Data Governance and Participation")

st.caption(
    "Farmer-centred data governance means understanding whether "
    "farmer information is captured and whether consent and approval "
    "indicators are recorded before data is used or shared."
)

governance_fields = [
    ("Farmer consent", consent),
    ("Data quality approval", quality),
    ("Governance approval", governance)
]

governance_rows = []

for label, column in governance_fields:

    if column:

        available = populated_count(column)

        governance_rows.append({
            "Governance indicator": label,
            "Records with values": available,
            "Positive indicators": positive_status_count(column),
            "Missing records": len(data) - available
        })

if governance_rows:

    governance_data = pd.DataFrame(governance_rows)

    left, right = st.columns(2)

    with left:

        show_chart(
            px.bar(
                governance_data,
                x="Governance indicator",
                y="Positive indicators",
                color="Governance indicator",
                title="Recorded positive governance indicators"
            )
        )

    with right:

        show_chart(
            px.bar(
                governance_data,
                x="Governance indicator",
                y="Missing records",
                color="Governance indicator",
                title="Missing governance information"
            )
        )

    with st.expander("View governance indicator details"):

        st.dataframe(
            governance_data,
            use_container_width=True,
            hide_index=True
        )

else:

    st.info(
        "The dataset does not currently contain recognised "
        "farmer consent or governance approval fields."
    )

st.caption(
    "A positive status value is a recorded indicator. It does not "
    "independently prove informed consent, valid permission or "
    "legal ownership of farmer data."
)

st.divider()


# ============================================================
# 15. PARTICIPANT DIRECTORY
# ============================================================

st.subheader("Participant Directory")

directory_cols = [
    column for column in [
        farmer,
        farmer_name,
        farmer_location,
        producer,
        producer_name,
        production_location,
        aggregator,
        aggregator_name,
        channel,
        crop,
        variety
    ]
    if column
]

if directory_cols:

    directory = (
        data[directory_cols]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    st.write(
        f"Displaying {len(directory):,} distinct participant "
        "information combinations in the selected view."
    )

    st.dataframe(
        directory,
        use_container_width=True,
        hide_index=True
    )

    directory_csv = directory.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download participant directory",
        data=directory_csv,
        file_name="AgriTraceX_Participant_Directory.csv",
        mime="text/csv"
    )

else:

    st.info(
        "Participant identification fields are unavailable."
    )

st.divider()


# ============================================================
# 16. SEARCHABLE PARTICIPANT RECORDS
# ============================================================

st.subheader("Search Participant Records")

st.write(
    "Search the participant dataset to investigate individual "
    "farmer, producer and aggregator records."
)

search_records(data, "participant_search")

st.divider()


# ============================================================
# 17. PAGE EXPLANATION
# ============================================================

show_explanation(
    "Farmers and aggregators",

    "This page examines farmer IDs, producer IDs, aggregator IDs, "
    "participant names where available, recorded locations, crop "
    "representation, distribution channels and seed transaction activity.",

    "Seed traceability depends on identifying the actors involved "
    "in each transaction. Understanding the participation of farmers, "
    "producers and aggregators helps explain how seed moves through "
    "the value chain and which organisations are involved.",

    "In a future Cardano integration, transactions can reference "
    "relevant participant identifiers to support accountability. "
    "A separate permission system should determine which actors "
    "are authorised to access or submit information. Farmer identities "
    "and sensitive personal information should remain protected "
    "off-chain rather than being placed directly on a public blockchain."
)


# ============================================================
# 18. DATA GOVERNANCE NOTICE
# ============================================================

st.info(
    "Important: Participant record counts are not necessarily "
    "unique individuals. A farmer, producer or aggregator can appear "
    "in multiple seed transactions. Recorded IDs and locations should "
    "also not be interpreted as independently verified identities "
    "or geographic locations."
)


# ============================================================
# 19. PAGE FOOTER
# ============================================================

st.caption(
    "AgriTraceX | Farmers, Producers, Aggregators and Seed Value Chain"
)
