
# pages/Blockchain_Data_Integrity_and_Verification.py

import streamlit as st
import pandas as pd
import plotly.express as px

from agritracex_utils import get_data, find_col


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Blockchain Data Integrity | AgriTraceX",
    page_icon="🔐",
    layout="wide"
)


# ============================================================
# 2. DASHBOARD DESIGN
# ============================================================

st.markdown("""
<style>
    .stApp {
        background-color: #080B0A;
        color: #F4F7F5;
    }

    h1, h2, h3 {
        color: #B7F34A !important;
    }

    .section-heading {
        color: #35D6E8;
        font-size: 22px;
        font-weight: 700;
        margin-top: 25px;
        margin-bottom: 12px;
    }

    .info-text {
        color: #C5CECA;
        font-size: 14px;
    }

    div[data-testid="stMetric"] {
        background-color: #151A18;
        border: 1px solid #303A34;
        padding: 16px;
        border-radius: 10px;
    }

    div[data-testid="stMetricLabel"] {
        color: #C5CECA;
    }

    div[data-testid="stMetricValue"] {
        color: #B7F34A;
    }

    .notice {
        background-color: #151A18;
        border-left: 4px solid #35D6E8;
        padding: 12px 16px;
        border-radius: 5px;
        margin: 12px 0;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. LOAD THE AGRITRACEX DATASET
# ============================================================

data = get_data()

if data is None or data.empty:
    st.error(
        "No dataset was loaded. Please check your CSV file "
        "and the data folder."
    )
    st.stop()

data = data.copy()

st.title("🔐 Blockchain, Data Integrity & Verification")

st.markdown("""
Monitor seed record integrity, transaction references, farmer consent,
data quality approvals and blockchain registration readiness.

This section examines whether the information required for accountable
seed traceability is available in the AgriTraceX dataset.
""")

st.divider()


# ============================================================
# 4. IDENTIFY DATASET COLUMNS
# ============================================================

def get_column(aliases):
    """Find a matching dataset column using the shared utility."""
    try:
        return find_col(data, aliases)
    except Exception:
        return None


batch_col = get_column([
    "batch_id", "seed_batch_id", "batch_number"
])

transaction_col = get_column([
    "transaction_id", "transaction_reference", "transfer_id"
])

hash_col = get_column([
    "record_hash", "hash", "current_hash"
])

previous_hash_col = get_column([
    "previous_event_hash", "previous_hash",
    "previous_record_hash", "parent_hash"
])

verification_col = get_column([
    "integrity_verified", "verification_status",
    "verified_status", "record_verified"
])

consent_col = get_column([
    "consent_approved", "farmer_consent",
    "consent_status", "consent_given"
])

quality_col = get_column([
    "data_quality_approved", "quality_approved",
    "data_quality_status"
])

governance_col = get_column([
    "governance_approved", "governance_status",
    "governance_verified"
])

cardano_col = get_column([
    "cardano_tx_reference", "cardano_transaction_id",
    "blockchain_tx_reference", "blockchain_transaction_id",
    "cardano_tx_hash"
])

registration_col = get_column([
    "cardano_registration_status", "blockchain_status",
    "registration_status", "on_chain_status"
])

timestamp_col = get_column([
    "event_timestamp", "transaction_date",
    "event_date", "date"
])

crop_col = get_column([
    "crop_type", "crop"
])

farmer_col = get_column([
    "farmer_id", "farmer_identifier"
])

sender_col = get_column([
    "sender_id", "source_id"
])

receiver_col = get_column([
    "receiver_id", "destination_id"
])


# ============================================================
# 5. HELPER FUNCTIONS
# ============================================================

def populated_count(column):
    """Count non-empty values in a column."""
    if not column or column not in data.columns:
        return 0

    values = data[column].astype("string").str.strip()

    return int(
        (values.notna() & (values != "")).sum()
    )


def unique_count(column):
    """Count unique, non-empty values."""
    if not column or column not in data.columns:
        return 0

    values = data[column].astype("string").str.strip()

    values = values[
        values.notna() & (values != "")
    ]

    return int(values.nunique())


def coverage_percentage(column):
    """Calculate the percentage of populated records."""
    if not column or column not in data.columns:
        return 0

    return round(
        populated_count(column) / len(data) * 100, 2
    )


def clean_status(column):
    """Return clean status labels, excluding empty values."""
    if not column or column not in data.columns:
        return pd.Series(dtype="object")

    values = data[column].astype("string").str.strip()

    values = values[
        values.notna() & (values != "")
    ]

    return values.astype(str)


def is_positive(value):
    """Recognise explicit positive approval or verification labels."""
    positive_values = {
        "yes", "true", "1", "approved", "verified",
        "confirmed", "valid", "complete", "completed",
        "consented", "registered", "passed"
    }

    return str(value).strip().lower() in positive_values


def positive_count(column):
    """Count explicit positive status labels."""
    values = clean_status(column)

    if values.empty:
        return 0

    return int(values.apply(is_positive).sum())


def show_section(title, explanation=None):
    st.markdown(
        f'<div class="section-heading">{title}</div>',
        unsafe_allow_html=True
    )

    if explanation:
        st.markdown(
            f'<div class="info-text">{explanation}</div>',
            unsafe_allow_html=True
        )


def show_sample_table(
    dataframe,
    title,
    key,
    default_size=20
):
    """Display a sample of records while retaining full-data export."""

    if dataframe.empty:
        st.info("No records are available for this table.")
        return

    st.markdown(f"**{title}**")

    sample_size = st.selectbox(
        "Number of records to display",
        options=[10, 20, 50, 100],
        index=1,
        key=key
    )

    st.dataframe(
        dataframe.head(sample_size),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"Showing {min(sample_size, len(dataframe)):,} "
        f"of {len(dataframe):,} available records."
    )

    csv_data = dataframe.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download full filtered register",
        data=csv_data,
        file_name=f"{key}_AgriTraceX.csv",
        mime="text/csv",
        key=f"{key}_download"
    )


# ============================================================
# 6. GLOBAL FILTERS
# ============================================================

filtered_data = data.copy()

with st.sidebar:
    st.header("Integrity Dashboard Filters")

    if crop_col:
        crop_values = sorted(
            data[crop_col]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        selected_crops = st.multiselect(
            "Filter by crop",
            options=crop_values,
            default=crop_values
        )

        filtered_data = filtered_data[
            filtered_data[crop_col].astype(str).isin(selected_crops)
        ]

    if registration_col:
        registration_values = sorted(
            filtered_data[registration_col]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        selected_registration = st.multiselect(
            "Cardano registration status",
            options=registration_values,
            default=registration_values
        )

        filtered_data = filtered_data[
            filtered_data[registration_col]
            .astype(str)
            .isin(selected_registration)
        ]

if filtered_data.empty:
    st.warning("No records match the selected filters.")
    st.stop()


# ============================================================
# 7. FILTERED DATA HELPERS
# ============================================================

def filtered_populated_count(column):
    if not column or column not in filtered_data.columns:
        return 0

    values = filtered_data[column].astype("string").str.strip()

    return int(
        (values.notna() & (values != "")).sum()
    )


def filtered_unique_count(column):
    if not column or column not in filtered_data.columns:
        return 0

    values = filtered_data[column].astype("string").str.strip()

    values = values[
        values.notna() & (values != "")
    ]

    return int(values.nunique())


def filtered_coverage(column):
    if not column or column not in filtered_data.columns:
        return 0

    return round(
        filtered_populated_count(column)
        / len(filtered_data) * 100,
        2
    )


def filtered_positive_count(column):
    if not column or column not in filtered_data.columns:
        return 0

    values = filtered_data[column].astype("string").str.strip()

    values = values[
        values.notna() & (values != "")
    ]

    return int(values.apply(is_positive).sum())


# ============================================================
# 8. KEY PERFORMANCE INDICATORS
# ============================================================

show_section(
    "1. Blockchain and Data Integrity Overview",
    "These indicators summarise the availability of traceability "
    "and governance information in the filtered dataset."
)

metric1, metric2, metric3, metric4 = st.columns(4)

with metric1:
    st.metric(
        "Seed Records",
        f"{len(filtered_data):,}"
    )

with metric2:
    st.metric(
        "Unique Seed Batches",
        f"{filtered_unique_count(batch_col):,}"
    )

with metric3:
    st.metric(
        "Transaction References",
        f"{filtered_unique_count(transaction_col):,}"
    )

with metric4:
    st.metric(
        "Records with Hash Values",
        f"{filtered_populated_count(hash_col):,}"
    )


metric5, metric6, metric7, metric8 = st.columns(4)

with metric5:
    st.metric(
        "Previous Hash References",
        f"{filtered_populated_count(previous_hash_col):,}"
    )

with metric6:
    st.metric(
        "Farmer IDs Recorded",
        f"{filtered_unique_count(farmer_col):,}"
    )

with metric7:
    st.metric(
        "Cardano References",
        f"{filtered_populated_count(cardano_col):,}"
    )

with metric8:
    st.metric(
        "Verified Status Records",
        f"{filtered_positive_count(verification_col):,}"
    )

st.divider()


# ============================================================
# 9. RECORD HASH ANALYSIS
# ============================================================

show_section(
    "2. Record Hash Availability and Analysis",
    "Record hashes can help identify whether stored records have "
    "changed, provided the hashing method and validation process "
    "are properly implemented."
)

if hash_col:

    hash_values = (
        filtered_data[hash_col]
        .astype("string")
        .str.strip()
    )

    valid_hash_values = hash_values[
        hash_values.notna() & (hash_values != "")
    ]

    hash_lengths = valid_hash_values.str.len()

    hash_analysis = pd.DataFrame({
        "Hash Length": hash_lengths.value_counts().index.astype(str),
        "Number of Records": hash_lengths.value_counts().values
    })

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Available Hash Values",
            f"{len(valid_hash_values):,}"
        )

        st.metric(
            "Unique Hash Values",
            f"{valid_hash_values.nunique():,}"
        )

        duplicate_hashes = (
            len(valid_hash_values)
            - valid_hash_values.nunique()
        )

        st.metric(
            "Repeated Hash Values",
            f"{duplicate_hashes:,}"
        )

    with col2:
        if not hash_analysis.empty:
            fig = px.bar(
                hash_analysis,
                x="Hash Length",
                y="Number of Records",
                title="Record Hash Length Distribution",
                text="Number of Records"
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#080B0A",
                plot_bgcolor="#151A18",
                font_color="white"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    st.info(
        "Hash length analysis describes the values stored in the CSV. "
        "It does not prove that the hashes are cryptographically secure "
        "or that the records have passed an integrity validation test."
    )

else:
    st.warning(
        "No record_hash column was found. Add a record hash field "
        "to support record-level integrity analysis."
    )

st.divider()


# ============================================================
# 10. PREVIOUS EVENT HASH REFERENCES
# ============================================================

show_section(
    "3. Previous Event Hash References",
    "Previous-event references can help establish links between "
    "successive seed movement records."
)

if previous_hash_col:

    previous_values = (
        filtered_data[previous_hash_col]
        .astype("string")
        .str.strip()
    )

    previous_populated = previous_values[
        previous_values.notna() & (previous_values != "")
    ]

    previous_missing = (
        len(filtered_data) - len(previous_populated)
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Previous Event References",
            f"{len(previous_populated):,}"
        )

        st.metric(
            "Records without Previous Reference",
            f"{previous_missing:,}"
        )

    with col2:
        previous_chart = pd.DataFrame({
            "Reference Status": [
                "Reference available",
                "Reference missing"
            ],
            "Records": [
                len(previous_populated),
                previous_missing
            ]
        })

        fig = px.pie(
            previous_chart,
            names="Reference Status",
            values="Records",
            title="Previous Event Reference Coverage",
            hole=0.55
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#080B0A",
            font_color="white"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

else:
    st.warning(
        "No previous_event_hash or equivalent column was found."
    )

st.divider()


# ============================================================
# 11. INTEGRITY VERIFICATION STATUS
# ============================================================

show_section(
    "4. Data Integrity Verification Status",
    "This section examines the verification labels recorded in "
    "the dataset. A recorded status is not independent proof "
    "that verification was actually performed."
)

if verification_col:

    verification_values = clean_status(verification_col)

    if not verification_values.empty:

        verification_summary = (
            verification_values
            .value_counts()
            .rename_axis("Verification Status")
            .reset_index(name="Records")
        )

        col1, col2 = st.columns(2)

        with col1:
            fig = px.bar(
                verification_summary,
                x="Verification Status",
                y="Records",
                color="Verification Status",
                title="Recorded Verification Status",
                text="Records"
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#080B0A",
                plot_bgcolor="#151A18",
                font_color="white",
                showlegend=False
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:
            st.metric(
                "Positive Verification Labels",
                f"{filtered_positive_count(verification_col):,}"
            )

            st.metric(
                "Verification Field Coverage",
                f"{filtered_coverage(verification_col):.1f}%"
            )

            st.dataframe(
                verification_summary,
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info("The verification column contains no recorded values.")

else:
    st.warning(
        "No integrity verification field was found in the dataset."
    )

st.divider()


# ============================================================
# 12. FARMER CONSENT MONITORING
# ============================================================

show_section(
    "5. Farmer Consent and Data Permissions",
    "Farmer consent is an important governance safeguard. "
    "The dashboard reports the labels recorded in the dataset; "
    "a populated field alone does not establish valid informed consent."
)

if consent_col:

    consent_values = clean_status(consent_col)

    if not consent_values.empty:

        consent_summary = (
            consent_values
            .value_counts()
            .rename_axis("Consent Status")
            .reset_index(name="Records")
        )

        col1, col2 = st.columns(2)

        with col1:
            fig = px.pie(
                consent_summary,
                names="Consent Status",
                values="Records",
                title="Recorded Farmer Consent Status",
                hole=0.5
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#080B0A",
                font_color="white"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:
            st.metric(
                "Positive Consent Labels",
                f"{filtered_positive_count(consent_col):,}"
            )

            st.metric(
                "Consent Field Coverage",
                f"{filtered_coverage(consent_col):.1f}%"
            )

            st.dataframe(
                consent_summary,
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info("No consent status values have been recorded.")

else:
    st.warning(
        "No farmer consent field was found. "
        "Consider adding a consent field to the dataset."
    )

st.divider()


# ============================================================
# 13. DATA QUALITY AND GOVERNANCE APPROVAL
# ============================================================

show_section(
    "6. Data Quality and Governance Approval",
    "These indicators help monitor whether records have been "
    "labelled as quality-approved and governance-approved."
)

approval_columns = []

if quality_col:
    approval_columns.append(quality_col)

if governance_col:
    approval_columns.append(governance_col)

if approval_columns:

    approval_rows = []

    for column in approval_columns:

        recorded = filtered_populated_count(column)

        approved = filtered_positive_count(column)

        approval_rows.append({
            "Governance Indicator": column,
            "Records with a Status": recorded,
            "Positive Status Labels": approved,
            "Field Coverage (%)": filtered_coverage(column)
        })

    approval_summary = pd.DataFrame(approval_rows)

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            approval_summary,
            x="Governance Indicator",
            y="Positive Status Labels",
            color="Governance Indicator",
            title="Data Quality and Governance Approvals",
            text="Positive Status Labels"
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#080B0A",
            plot_bgcolor="#151A18",
            font_color="white",
            showlegend=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        st.dataframe(
            approval_summary,
            use_container_width=True,
            hide_index=True
        )

else:
    st.warning(
        "Data quality approval and governance approval columns "
        "were not found."
    )

st.divider()


# ============================================================
# 14. CARDANO BLOCKCHAIN REFERENCE MONITORING
# ============================================================

show_section(
    "7. Cardano Blockchain Registration References",
    "This section examines whether Cardano or blockchain transaction "
    "references have been stored alongside seed records."
)

if cardano_col:

    cardano_values = (
        filtered_data[cardano_col]
        .astype("string")
        .str.strip()
    )

    available_references = cardano_values[
        cardano_values.notna() & (cardano_values != "")
    ]

    missing_references = (
        len(filtered_data) - len(available_references)
    )

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Records with Blockchain References",
            f"{len(available_references):,}"
        )

        st.metric(
            "Unique Blockchain References",
            f"{available_references.nunique():,}"
        )

        st.metric(
            "Records without Blockchain References",
            f"{missing_references:,}"
        )

    with col2:

        cardano_summary = pd.DataFrame({
            "Reference Status": [
                "Reference available",
                "Reference missing"
            ],
            "Records": [
                len(available_references),
                missing_references
            ]
        })

        fig = px.pie(
            cardano_summary,
            names="Reference Status",
            values="Records",
            title="Blockchain Reference Availability",
            hole=0.5
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#080B0A",
            font_color="white"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

else:
    st.warning(
        "No Cardano or blockchain transaction reference column "
        "was found in the dataset."
    )


if registration_col:

    st.markdown("**Recorded Blockchain Registration Status**")

    registration_summary = (
        clean_status(registration_col)
        .value_counts()
        .rename_axis("Registration Status")
        .reset_index(name="Records")
    )

    if not registration_summary.empty:

        fig = px.bar(
            registration_summary,
            x="Registration Status",
            y="Records",
            color="Registration Status",
            title="Blockchain Registration Status",
            text="Records"
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#080B0A",
            plot_bgcolor="#151A18",
            font_color="white",
            showlegend=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

else:
    st.info(
        "A separate Cardano registration status field was not found. "
        "Reference availability is shown above where possible."
    )

st.warning(
    "Important: A blockchain transaction reference stored in a CSV "
    "does not prove that the transaction exists on Cardano. "
    "Actual confirmation requires checking the transaction ID "
    "against the appropriate Cardano network."
)

st.divider()


# ============================================================
# 15. BLOCKCHAIN DATA REQUIREMENTS AND READINESS
# ============================================================

show_section(
    "8. Blockchain Data Requirements and Readiness",
    "This assessment checks whether important fields are available "
    "for a future blockchain integration. It is a field-availability "
    "assessment, not a certification of production readiness."
)

readiness_requirements = [
    ("Seed batch identity", batch_col),
    ("Transaction identity", transaction_col),
    ("Record hash", hash_col),
    ("Previous event hash", previous_hash_col),
    ("Integrity verification status", verification_col),
    ("Farmer consent information", consent_col),
    ("Data quality approval", quality_col),
    ("Governance approval", governance_col),
    ("Cardano transaction reference", cardano_col),
    ("Event timestamp", timestamp_col),
    ("Sender identity", sender_col),
    ("Receiver identity", receiver_col),
]

readiness_rows = []

for requirement, column in readiness_requirements:

    available = bool(
        column and column in filtered_data.columns
    )

    readiness_rows.append({
        "Blockchain Requirement": requirement,
        "Dataset Column": column if available else "Not found",
        "Availability": (
            "Field available" if available else "Missing field"
        ),
        "Records Populated": (
            filtered_populated_count(column) if available else 0
        ),
        "Coverage (%)": (
            filtered_coverage(column) if available else 0
        )
    })

readiness_df = pd.DataFrame(readiness_rows)

available_fields = int(
    (readiness_df["Availability"] == "Field available").sum()
)

missing_fields = len(readiness_df) - available_fields

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Available Requirements",
        f"{available_fields}/{len(readiness_df)}"
    )

with col2:
    st.metric(
        "Missing Requirements",
        f"{missing_fields}"
    )

with col3:
    st.metric(
        "Field Availability",
        f"{available_fields / len(readiness_df) * 100:.1f}%"
    )

st.dataframe(
    readiness_df,
    use_container_width=True,
    hide_index=True
)

st.caption(
    "A field being available means the dataset contains that column. "
    "It does not establish that its values are accurate, authorised "
    "or independently verified."
)

st.divider()


# ============================================================
# 16. EVENT TIMELINE
# ============================================================

show_section(
    "9. Seed Transaction and Event Timeline",
    "Explore the recorded timing of seed transactions or events."
)

if timestamp_col:

    timeline_data = filtered_data.copy()

    timeline_data["_event_date"] = pd.to_datetime(
        timeline_data[timestamp_col],
        errors="coerce"
    )

    timeline_data = timeline_data.dropna(
        subset=["_event_date"]
    )

    if not timeline_data.empty:

        timeline_data["_month"] = (
            timeline_data["_event_date"]
            .dt.to_period("M")
            .astype(str)
        )

        monthly_events = (
            timeline_data.groupby("_month")
            .size()
            .reset_index(name="Recorded Events")
        )

        fig = px.line(
            monthly_events,
            x="_month",
            y="Recorded Events",
            markers=True,
            title="Monthly Recorded Seed Events"
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#080B0A",
            plot_bgcolor="#151A18",
            font_color="white",
            xaxis_title="Month",
            yaxis_title="Number of Recorded Events"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:
        st.info(
            "No valid dates were found in the selected records."
        )

else:
    st.info(
        "No transaction date or event timestamp column was found."
    )

st.divider()


# ============================================================
# 17. SEARCHABLE INTEGRITY REGISTER
# ============================================================

show_section(
    "10. Searchable Blockchain Integrity Register",
    "Search recorded seed batches, transactions, hash references, "
    "participants and Cardano references."
)

searchable_columns = [
    column for column in [
        batch_col,
        transaction_col,
        hash_col,
        previous_hash_col,
        farmer_col,
        sender_col,
        receiver_col,
        cardano_col,
        registration_col,
        verification_col
    ]
    if column and column in filtered_data.columns
]

search_text = st.text_input(
    "Search the integrity register",
    placeholder="Enter a batch ID, transaction ID, hash or farmer ID..."
)

search_results = filtered_data.copy()

if search_text.strip() and searchable_columns:

    search_mask = pd.Series(
        False,
        index=search_results.index
    )

    for column in searchable_columns:

        search_mask = search_mask | (
            search_results[column]
            .astype("string")
            .str.contains(
                search_text.strip(),
                case=False,
                na=False,
                regex=False
            )
        )

    search_results = search_results[search_mask]

elif search_text.strip() and not searchable_columns:

    st.warning(
        "No searchable identifier columns were found."
    )

st.caption(
    f"{len(search_results):,} matching records found."
)


# ============================================================
# 18. SELECTED INTEGRITY REGISTER COLUMNS
# ============================================================

integrity_columns = list(dict.fromkeys([
    column for column in [
        batch_col,
        transaction_col,
        hash_col,
        previous_hash_col,
        verification_col,
        consent_col,
        quality_col,
        governance_col,
        cardano_col,
        registration_col,
        timestamp_col
    ]
    if column and column in search_results.columns
]))

if integrity_columns:

    integrity_register = search_results[
        integrity_columns
    ].copy()

    show_sample_table(
        integrity_register,
        "Blockchain Integrity Register",
        "integrity_register",
        default_size=20
    )

else:
    st.warning(
        "No suitable integrity columns were found for the register."
    )

st.divider()


# ============================================================
# 19. DATA GOVERNANCE EXPLANATION
# ============================================================

show_section(
    "11. Why Blockchain Data Integrity Matters"
)

governance_explanation = pd.DataFrame([
    {
        "Governance Area": "Farmer Consent",
        "Purpose": (
            "Records whether the farmer's consent status "
            "has been captured."
        ),
        "Value to Seed Systems": (
            "Supports responsible use of farmer-contributed data."
        )
    },
    {
        "Governance Area": "Record Hash",
        "Purpose": (
            "Provides a record reference that can support "
            "integrity checking."
        ),
        "Value to Seed Systems": (
            "Helps detect changes when a defined hashing "
            "and validation process is used."
        )
    },
    {
        "Governance Area": "Previous Event Reference",
        "Purpose": (
            "Links a movement record to a previous event."
        ),
        "Value to Seed Systems": (
            "Supports chronological seed traceability."
        )
    },
    {
        "Governance Area": "Data Quality Approval",
        "Purpose": (
            "Captures a recorded data quality approval status."
        ),
        "Value to Seed Systems": (
            "Encourages accurate and consistent seed records."
        )
    },
    {
        "Governance Area": "Blockchain Reference",
        "Purpose": (
            "Stores a reference associated with a blockchain event."
        ),
        "Value to Seed Systems": (
            "Can support independent transaction lookup "
            "when the reference is verified on the network."
        )
    },
    {
        "Governance Area": "Access and Accountability",
        "Purpose": (
            "Supports controlled access and responsible "
            "data management."
        ),
        "Value to Seed Systems": (
            "Helps protect farmer information and clarify "
            "responsibilities among seed system participants."
        )
    }
])

st.dataframe(
    governance_explanation,
    use_container_width=True,
    hide_index=True
)


# ============================================================
# 20. IMPORTANT DATA GOVERNANCE NOTICE
# ============================================================

st.markdown("""
<div class="notice">

<strong>AgriTraceX Data Governance Principle</strong>

Farmers are important contributors of agricultural data.
The collection and use of their information should be based on
appropriate consent, clearly defined permissions and transparent
data governance practices.

A blockchain record can support traceability and accountability,
but it does not automatically establish data ownership, valid consent,
data accuracy or permission to redistribute farmer information.

Personal farmer information should not be placed directly on a
public blockchain without appropriate privacy and security safeguards.

</div>
""", unsafe_allow_html=True)


# ============================================================
# 21. FOOTER
# ============================================================

st.divider()

st.markdown("""
<div style="text-align:center; color:#9AA7A0; padding:15px;">

<strong style="color:#B7F34A;">AgriTraceX</strong>

<br>

Seed Traceability | Data Governance | Blockchain Integrity

<br>

<small>
Supporting transparent, accountable and farmer-centred seed systems.
</small>

</div>
""", unsafe_allow_html=True)
