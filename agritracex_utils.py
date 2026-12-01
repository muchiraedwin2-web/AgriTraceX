
# ============================================================
# AGRITRACEX
# SHARED UTILITIES
# Seed Traceability | Data Governance | Blockchain Readiness
# ============================================================

from pathlib import Path
import re

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


# ============================================================
# 1. PROJECT PATHS AND DESIGN CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent

DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "Assets"

# Preferred dataset filename.
PREFERRED_DATASET = DATA_DIR / "AgriTraceX_Enhanced_Traceability.csv"

# Alternative names supported if the preferred file is absent.
DATASET_CANDIDATES = [
    PREFERRED_DATASET,
    DATA_DIR / "AgriTraceX.csv",
    DATA_DIR / "AgriTraceX_Enhanced.csv",
    DATA_DIR / "AgriTraceX_Dataset.csv"
]

# Shared dashboard colours.
BACKGROUND = "#080B0A"
PANEL = "#151A18"
PANEL_LIGHT = "#1C2420"

LIME = "#B7F34A"
CYAN = "#35D6E8"
AMBER = "#FFB84D"
VIOLET = "#A78BFA"
CORAL = "#FF6B81"
GREEN = "#4ADE80"
PINK = "#F472B6"

WHITE = "#F4F7F5"
MUTED = "#AAB5AE"

CHART_COLOURS = [
    LIME,
    CYAN,
    AMBER,
    VIOLET,
    CORAL,
    GREEN,
    PINK
]

# Shared Plotly theme.
px.defaults.template = "plotly_dark"
px.defaults.color_discrete_sequence = CHART_COLOURS


# ============================================================
# 2. DATASET LOCATION
# ============================================================

def get_dataset_path():
    """
    Locate the AgriTraceX CSV dataset.

    Priority:
    1. AgriTraceX_Enhanced_Traceability.csv
    2. Recognised alternative filenames.
    3. A single CSV file in the data folder.

    If several unknown CSV files exist, the function asks the
    user to specify the correct dataset instead of guessing.
    """

    for path in DATASET_CANDIDATES:
        if path.exists():
            return path

    if DATA_DIR.exists():

        csv_files = list(DATA_DIR.glob("*.csv"))

        if len(csv_files) == 1:
            return csv_files[0]

        if len(csv_files) > 1:

            available = "\n".join(
                f"- {file.name}" for file in csv_files
            )

            st.error(
                "Multiple CSV files were found in the data folder. "
                "Please set DATA_PATH to the correct AgriTraceX dataset."
            )

            st.code(available)
            st.stop()

    return PREFERRED_DATASET


DATA_PATH = get_dataset_path()


# ============================================================
# 3. SEED IMAGE LOCATION
# ============================================================

def get_seed_image_path():
    """
    Locate the seed image in the Assets folder.

    Supports PNG, JPG, JPEG and JNG filenames.
    Note that the actual image format must be supported by Streamlit.
    """

    image_candidates = [
        ASSETS_DIR / "Seeds image.png",
        ASSETS_DIR / "Seeds image.jpg",
        ASSETS_DIR / "Seeds image.jpeg",
        ASSETS_DIR / "Seeds image.jng"
    ]

    for image_path in image_candidates:

        if image_path.exists():
            return image_path

    if ASSETS_DIR.exists():

        matching_images = [
            path for path in ASSETS_DIR.iterdir()
            if path.is_file()
            and path.stem.lower() == "seeds image"
        ]

        if matching_images:
            return matching_images[0]

    return None


# ============================================================
# 4. COLUMN NAME NORMALISATION
# ============================================================

def normalise_name(name):
    """
    Convert column names into consistent lowercase names.

    Example:
    'Batch ID' becomes 'batch_id'
    'Quantity Dispatched (kg)' becomes 'quantity_dispatched_kg'
    """

    name = str(name).strip().lower()

    name = re.sub(
        r"[^a-z0-9]+",
        "_",
        name
    )

    return name.strip("_")


# ============================================================
# 5. DATA LOADING
# ============================================================

@st.cache_data(show_spinner="Loading AgriTraceX records...")
def load_csv(path, modified_time):
    """
    Load and clean the AgriTraceX CSV dataset.

    The modified_time argument allows Streamlit to refresh
    cached data when the CSV file changes.

    Existing record_hash values are preserved.
    No hashes or transaction references are regenerated.
    """

    df = pd.read_csv(path)

    # Normalise column names.
    df.columns = [
        normalise_name(column)
        for column in df.columns
    ]

    # Remove entirely empty rows.
    df = df.dropna(how="all").copy()

    # Replace blank text values with proper missing values.
    for column in df.select_dtypes(include="object").columns:

        df[column] = df[column].replace(
            r"^\s*$",
            pd.NA,
            regex=True
        )

    return df


def get_data():
    """
    Load the shared dataset used across all dashboard pages.
    """

    current_path = get_dataset_path()

    if not current_path.exists():

        st.error(
            f"AgriTraceX dataset not found: {current_path}"
        )

        st.info(
            "Place the CSV dataset inside the data folder. "
            "The preferred filename is "
            "AgriTraceX_Enhanced_Traceability.csv."
        )

        st.stop()

    modified_time = current_path.stat().st_mtime

    return load_csv(
        str(current_path),
        modified_time
    )


# ============================================================
# 6. COLUMN DETECTION AND CLEANING
# ============================================================

def find_col(df, *names):
    """
    Detect a column using one or more possible names.

    Example:
    find_col(df, 'batch_id', 'Batch ID')
    """

    if df is None or df.empty:
        if df is None:
            return None

    for name in names:

        key = normalise_name(name)

        if key in df.columns:
            return key

    return None


def numbers(df, column):
    """
    Convert a dataset column into numeric values.

    Supports values such as:
    1,500
    45.5
    90%
    """

    if (
        not column
        or df is None
        or column not in df.columns
    ):

        return pd.Series(
            index=df.index if df is not None else None,
            dtype=float
        )

    values = df[column].astype("string")

    values = (
        values
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.strip()
    )

    return pd.to_numeric(
        values,
        errors="coerce"
    )


def dates(df, column):
    """
    Convert a dataset column into datetime values.
    """

    if (
        not column
        or df is None
        or column not in df.columns
    ):

        return pd.Series(
            index=df.index if df is not None else None,
            dtype="datetime64[ns]"
        )

    return pd.to_datetime(
        df[column],
        errors="coerce"
    )


def unique_count(df, column):
    """
    Count distinct non-empty values in a column.
    """

    if (
        not column
        or df is None
        or column not in df.columns
    ):
        return 0

    return int(
        df[column]
        .dropna()
        .astype(str)
        .nunique()
    )


def populated_count(df, column):
    """
    Count non-missing values in a column.
    """

    if (
        not column
        or df is None
        or column not in df.columns
    ):
        return 0

    return int(
        df[column].notna().sum()
    )


def coverage_percentage(df, column):
    """
    Calculate the percentage of populated records in a column.
    """

    if (
        not column
        or df is None
        or column not in df.columns
        or len(df) == 0
    ):
        return 0.0

    return round(
        df[column].notna().mean() * 100,
        1
    )


def format_kg(value):
    """
    Format quantities in kilograms.
    """

    return f"{value:,.1f} kg"


# ============================================================
# 7. SHARED PAGE HEADINGS
# ============================================================

def page_heading(eyebrow, title, description):
    """
    Consistent page heading for all five dashboard modules.
    """

    st.markdown(
        f"""
        <div style="
            color:{LIME};
            font-size:11px;
            font-weight:800;
            letter-spacing:2px;
            text-transform:uppercase;
            margin-bottom:8px;
        ">
            {eyebrow}
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <h1 style="
            color:{CYAN};
            font-size:32px;
            font-weight:800;
            margin-bottom:8px;
        ">
            {title}
        </h1>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <p style="
            color:{WHITE};
            font-size:14px;
            line-height:1.7;
            margin-bottom:22px;
        ">
            {description}
        </p>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# 8. SHARED KPI CARDS
# ============================================================

def show_kpis(items):
    """
    Display consistent KPI metrics across dashboard pages.

    Expected format:
    [
        ('Label', 'Value', 'Explanation'),
        ...
    ]
    """

    if not items:
        return

    cols = st.columns(len(items))

    for col, item in zip(cols, items):

        label, value, help_text = item

        with col:

            st.metric(
                label=label,
                value=value,
                help=help_text
            )


# ============================================================
# 9. COMMON INTERACTIVE FILTERS
# ============================================================

def global_filters(df, prefix="agritracex"):
    """
    Shared interactive crop and seed-category filters.

    The returned DataFrame is used by dashboard statistics
    and visualisations.
    """

    if df is None:
        return pd.DataFrame()

    result = df.copy()

    st.sidebar.markdown(
        """
        <h3 style="color:#35D6E8;">
            Explore seed records
        </h3>
        """,
        unsafe_allow_html=True
    )

    crop_col = find_col(
        result,
        "crop_type",
        "crop"
    )

    category_col = find_col(
        result,
        "seed_category",
        "category"
    )

    # Crop filter.
    if crop_col:

        choices = sorted(
            result[crop_col]
            .dropna()
            .astype(str)
            .unique()
        )

        selected = st.sidebar.multiselect(
            "Crop type",
            choices,
            default=choices,
            key=f"{prefix}_crop"
        )

        result = result[
            result[crop_col]
            .astype(str)
            .isin(selected)
        ]

    # Seed category filter.
    if category_col:

        choices = sorted(
            result[category_col]
            .dropna()
            .astype(str)
            .unique()
        )

        selected = st.sidebar.multiselect(
            "Seed category",
            choices,
            default=choices,
            key=f"{prefix}_category"
        )

        result = result[
            result[category_col]
            .astype(str)
            .isin(selected)
        ]

    st.sidebar.divider()

    st.sidebar.metric(
        "Records in current view",
        f"{len(result):,}"
    )

    st.sidebar.caption(
        f"Source dataset: {len(df):,} records"
    )

    return result


# ============================================================
# 10. SHARED CHART STYLING
# ============================================================

def style_chart(fig, height=380):
    """
    Apply the AgriTraceX black background and colourful
    chart appearance to Plotly charts.
    """

    fig.update_layout(

        template="plotly_dark",

        height=height,

        paper_bgcolor=BACKGROUND,

        plot_bgcolor=PANEL,

        font=dict(
            family="DM Sans, Segoe UI, sans-serif",
            color=WHITE,
            size=12
        ),

        title=dict(
            font=dict(
                size=17,
                color=CYAN
            ),
            x=0.02
        ),

        margin=dict(
            l=15,
            r=15,
            t=60,
            b=30
        ),

        hovermode="closest",

        legend=dict(
            title_text="",
            font=dict(color=WHITE),
            bgcolor="rgba(0,0,0,0)"
        )
    )

    fig.update_xaxes(
        gridcolor="#29352E",
        zerolinecolor="#435347",
        tickfont=dict(color=WHITE)
    )

    fig.update_yaxes(
        gridcolor="#29352E",
        zerolinecolor="#435347",
        tickfont=dict(color=WHITE)
    )

    return fig


def show_chart(fig, height=380):
    """
    Display a consistently styled interactive Plotly chart.
    """

    fig = style_chart(
        fig,
        height=height
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ============================================================
# 11. EXPLANATION AND LEARNING PANELS
# ============================================================

def show_explanation(title, what, why, ledger):
    """
    Explain the relevance of a dashboard section.
    """

    with st.expander(
        f"Understand the blockchain connection: {title}"
    ):

        st.markdown(
            f"**What this section examines**"
        )

        st.write(what)

        st.markdown(
            "**Why it matters**"
        )

        st.write(why)

        st.markdown(
            "**How it supports a future ledger**"
        )

        st.write(ledger)


# ============================================================
# 12. DATA QUALITY FUNCTIONS
# ============================================================

def completeness_by_column(df):
    """
    Calculate the percentage of populated values in each field.
    """

    if df is None or df.empty:

        return pd.DataFrame(
            columns=[
                "Field",
                "Completeness (%)",
                "Missing records"
            ]
        )

    values = []

    for column in df.columns:

        populated = int(
            df[column].notna().sum()
        )

        missing = int(
            df[column].isna().sum()
        )

        coverage = (
            populated / len(df)
        ) * 100

        values.append({
            "Field": column,
            "Completeness (%)": round(coverage, 1),
            "Missing records": missing
        })

    return (
        pd.DataFrame(values)
        .sort_values(
            "Completeness (%)",
            ascending=True
        )
        .reset_index(drop=True)
    )


def overall_completeness(df):
    """
    Calculate overall dataset cell completeness.

    This measures populated cells, not data accuracy.
    """

    if df is None or df.empty:
        return 0.0

    total = df.shape[0] * df.shape[1]

    if total == 0:
        return 0.0

    populated = df.notna().sum().sum()

    return round(
        populated / total * 100,
        1
    )


def duplicate_batch_count(df):
    """
    Count repeated batch IDs after the first occurrence.

    This does not automatically mean a batch is invalid:
    one batch may legitimately have multiple movement records.
    """

    batch = find_col(
        df,
        "batch_id"
    )

    if not batch:
        return 0

    return int(
        df[batch]
        .dropna()
        .astype(str)
        .duplicated()
        .sum()
    )


def duplicate_record_count(df):
    """
    Count fully duplicated rows.
    """

    if df is None or df.empty:
        return 0

    return int(
        df.duplicated().sum()
    )


def missing_value_summary(df):
    """
    Summarise missing values across dataset fields.
    """

    if df is None or df.empty:

        return pd.DataFrame(
            columns=[
                "Field",
                "Missing records",
                "Missing (%)"
            ]
        )

    rows = []

    for column in df.columns:

        missing = int(
            df[column].isna().sum()
        )

        missing_percentage = (
            missing / len(df)
        ) * 100

        rows.append({
            "Field": column,
            "Missing records": missing,
            "Missing (%)": round(
                missing_percentage,
                1
            )
        })

    return (
        pd.DataFrame(rows)
        .sort_values(
            "Missing (%)",
            ascending=False
        )
        .reset_index(drop=True)
    )


# ============================================================
# 13. BLOCKCHAIN READINESS ASSESSMENT
# ============================================================

def blockchain_readiness(df):
    """
    Assess whether the dataset contains fields relevant
    to seed traceability and future blockchain integration.

    IMPORTANT:
    Field availability does not prove:
    - valid farmer consent
    - legal data ownership
    - authorised access
    - record accuracy
    - successful Cardano registration
    """

    requirements = {

        "Seed batch identity": [
            "batch_id"
        ],

        "Transaction identity": [
            "transaction_id"
        ],

        "Sender identification": [
            "sender_id"
        ],

        "Receiver identification": [
            "receiver_id"
        ],

        "Event timestamp": [
            "event_timestamp",
            "transaction_date"
        ],

        "Record hash reference": [
            "record_hash"
        ],

        "Previous event reference": [
            "previous_event_hash"
        ],

        "Verification status": [
            "verification_status"
        ],

        "Farmer identification": [
            "farmer_id"
        ],

        "Consent evidence": [
            "consent_status",
            "consent_approved"
        ],

        "Access permissions": [
            "access_permission",
            "permission_status"
        ],

        "Data ownership information": [
            "data_owner",
            "ownership_status"
        ],

        "Data quality approval": [
            "data_quality_approved",
            "quality_approval_status"
        ],

        "Governance approval": [
            "governance_approved",
            "governance_status"
        ],

        "Blockchain transaction reference": [
            "blockchain_tx_id"
        ]
    }

    rows = []

    for requirement, alternatives in requirements.items():

        column = find_col(
            df,
            *alternatives
        )

        if column:

            coverage = coverage_percentage(
                df,
                column
            )

            populated = populated_count(
                df,
                column
            )

            rows.append({

                "Requirement": requirement,

                "Dataset field": column,

                "Status": "Field available",

                "Records populated": populated,

                "Coverage (%)": coverage

            })

        else:

            rows.append({

                "Requirement": requirement,

                "Dataset field": "Not captured",

                "Status": "Missing field",

                "Records populated": 0,

                "Coverage (%)": 0.0

            })

    return pd.DataFrame(rows)


def show_blockchain_readiness(df):
    """
    Display a shared blockchain readiness report.
    """

    st.markdown(
        f"<h3 style='color:{CYAN};'>Blockchain Readiness Assessment</h3>",
        unsafe_allow_html=True
    )

    st.write(
        "Check whether the dataset contains the information "
        "needed to identify, trace, verify and govern seed records."
    )

    report = blockchain_readiness(df)

    available = int(
        (report["Status"] == "Field available").sum()
    )

    missing = int(
        (report["Status"] == "Missing field").sum()
    )

    show_kpis([
        (
            "Requirements assessed",
            f"{len(report):,}",
            "Traceability and governance requirements checked"
        ),
        (
            "Available fields",
            f"{available:,}",
            "Fields present in the dataset"
        ),
        (
            "Missing fields",
            f"{missing:,}",
            "Fields not currently captured"
        )
    ])

    st.dataframe(
        report,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "This is a dataset-readiness assessment, not proof of legal "
        "compliance, valid consent, data accuracy or Cardano registration."
    )


# ============================================================
# 14. GOVERNANCE FIELD SUMMARY
# ============================================================

def governance_field_summary(df):
    """
    Summarise the actual availability and coverage of governance fields.

    These fields are not inferred from farmer IDs or hash references.
    """

    governance_fields = {

        "Consent": [
            "consent_status",
            "consent_approved"
        ],

        "Access permission": [
            "access_permission",
            "permission_status"
        ],

        "Data ownership": [
            "data_owner",
            "ownership_status"
        ],

        "Data quality approval": [
            "data_quality_approved",
            "quality_approval_status"
        ],

        "Governance approval": [
            "governance_approved",
            "governance_status"
        ],

        "Integrity verification": [
            "integrity_verified",
            "verification_status"
        ]
    }

    rows = []

    for label, alternatives in governance_fields.items():

        column = find_col(
            df,
            *alternatives
        )

        if column:

            rows.append({

                "Governance dimension": label,

                "Dataset field": column,

                "Field available": "Yes",

                "Populated records": populated_count(
                    df,
                    column
                ),

                "Coverage (%)": coverage_percentage(
                    df,
                    column
                )

            })

        else:

            rows.append({

                "Governance dimension": label,

                "Dataset field": "Not captured",

                "Field available": "No",

                "Populated records": 0,

                "Coverage (%)": 0.0

            })

    return pd.DataFrame(rows)


# ============================================================
# 15. SEARCH AND DOWNLOAD
# ============================================================

def search_records(df, prefix="records"):
    """
    Search the seed register and download matching records.

    Searches across all dataset columns.
    """

    st.markdown(
        f"<h3 style='color:{CYAN};'>Search the Seed Register</h3>",
        unsafe_allow_html=True
    )

    if df is None or df.empty:

        st.info(
            "There are no records available to search."
        )

        return pd.DataFrame()

    query = st.text_input(
        "Search batch, farmer, producer, transaction or location",
        key=f"{prefix}_search",
        placeholder="Enter a search term..."
    )

    if query.strip():

        mask = df.astype(str).apply(

            lambda col: col.str.contains(
                query,
                case=False,
                regex=False,
                na=False
            )

        ).any(axis=1)

        result = df[mask].copy()

    else:

        result = df.copy()

    st.caption(
        f"{len(result):,} matching records"
    )

    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download displayed records (CSV)",

        data=result.to_csv(
            index=False
        ).encode("utf-8"),

        file_name="AgriTraceX_filtered_records.csv",

        mime="text/csv",

        key=f"{prefix}_download"
    )

    return result


# ============================================================
# 16. TRACE A SEED BATCH
# ============================================================

def trace_seed_batch(df, prefix="batch_trace"):
    """
    Trace a selected batch using its recorded dataset events.

    Displays:
    - Batch identity
    - Recorded dispatches and receipts
    - Sender and receiver
    - Transaction references
    - Event timeline
    - Verification and hash references
    """

    st.markdown(
        f"<h3 style='color:{CYAN};'>Trace a Seed Batch</h3>",
        unsafe_allow_html=True
    )

    st.write(
        "Enter or select a batch ID to inspect its recorded "
        "production, dispatch, receipt and distribution history."
    )

    if df is None or df.empty:

        st.info(
            "No seed records are available for tracing."
        )

        return

    batch_col = find_col(
        df,
        "batch_id"
    )

    if not batch_col:

        st.warning(
            "The dataset does not contain a batch_id field."
        )

        return

    batches = sorted(
        df[batch_col]
        .dropna()
        .astype(str)
        .unique()
    )

    if not batches:

        st.info(
            "No batch identifiers are available."
        )

        return

    selected_batch = st.selectbox(
        "Select seed batch",
        batches,
        key=f"{prefix}_select"
    )

    records = df[
        df[batch_col].astype(str) == selected_batch
    ].copy()

    st.markdown(
        f"### Batch: `{selected_batch}`"
    )

    # Identify relevant columns.
    sender = find_col(records, "sender_id")
    receiver = find_col(records, "receiver_id")

    dispatched = find_col(
        records,
        "quantity_dispatched_kg"
    )

    received = find_col(
        records,
        "quantity_received_kg"
    )

    transaction = find_col(
        records,
        "transaction_id"
    )

    event_time = find_col(
        records,
        "event_timestamp",
        "transaction_date"
    )

    event_type = find_col(
        records,
        "event_type"
    )

    verification = find_col(
        records,
        "verification_status"
    )

    record_hash = find_col(
        records,
        "record_hash"
    )

    previous_hash = find_col(
        records,
        "previous_event_hash"
    )

    blockchain_tx = find_col(
        records,
        "blockchain_tx_id"
    )

    # Calculate recorded movement totals.
    dispatch_total = (
        numbers(records, dispatched).sum()
        if dispatched else 0
    )

    receipt_total = (
        numbers(records, received).sum()
        if received else 0
    )

    difference = (
        dispatch_total - receipt_total
    )

    # Batch KPIs.
    show_kpis([

        (
            "Records for batch",
            f"{len(records):,}",
            "Rows associated with this batch"
        ),

        (
            "Dispatched",
            format_kg(dispatch_total),
            "Sum of recorded dispatch quantities"
        ),

        (
            "Received",
            format_kg(receipt_total),
            "Sum of recorded receipt quantities"
        ),

        (
            "Dispatch/receipt difference",
            format_kg(difference),
            "Positive means recorded dispatch exceeds recorded receipt"
        )

    ])

    # Build a clean list of available display fields.
    display_columns = [

        column for column in [

            batch_col,

            find_col(records, "crop_type"),

            find_col(records, "variety_name"),

            transaction,

            event_type,

            sender,

            receiver,

            event_time,

            dispatched,

            received,

            verification,

            record_hash,

            previous_hash,

            blockchain_tx

        ]

        if column is not None

    ]

    # Remove repeated column names.
    display_columns = list(
        dict.fromkeys(display_columns)
    )

    # Sort the records by their event date.
    if event_time:

        records["_sort_time"] = dates(
            records,
            event_time
        )

        records = records.sort_values(
            "_sort_time",
            na_position="last"
        )

    # Event timeline.
    st.markdown("#### Recorded movement history")

    if event_time and event_type:

        timeline = records.copy()

        timeline["_event_date"] = dates(
            timeline,
            event_time
        )

        timeline = timeline.dropna(
            subset=["_event_date"]
        )

        if not timeline.empty:

            fig = px.scatter(

                timeline,

                x="_event_date",

                y=event_type,

                color=verification if verification else None,

                hover_data=[

                    column for column in [

                        sender,

                        receiver,

                        transaction,

                        dispatched,

                        received

                    ]

                    if column

                ],

                title="Seed batch event timeline",

                color_discrete_sequence=CHART_COLOURS

            )

            show_chart(
                fig,
                height=350
            )

        else:

            st.info(
                "No valid event dates are available for the timeline."
            )

    else:

        st.info(
            "An event timestamp and event type are required "
            "to display a chronological event timeline."
        )

    # Movement history table.
    st.markdown("#### Batch transaction records")

    st.dataframe(
        records[display_columns],
        use_container_width=True,
        hide_index=True
    )

    # Reconciliation messages.
    if difference > 0:

        st.warning(
            "Recorded dispatch quantity exceeds recorded receipt quantity. "
            "Investigate the difference; it is not automatically proof of loss."
        )

    elif difference < 0:

        st.info(
            "Recorded receipt quantity exceeds recorded dispatch quantity. "
            "Check whether the records cover matching transactions and periods."
        )

    else:

        st.success(
            "Aggregate recorded dispatch and receipt quantities match."
        )

    # Blockchain reference explanation.
    st.caption(
        "The batch trace displays events present in the CSV. "
        "It does not independently confirm physical delivery or "
        "on-chain registration."
    )


# ============================================================
# 17. DATA GOVERNANCE PRINCIPLES
# ============================================================

def governance_principles():
    """
    Explain the roles and responsibilities of participants
    in the AgriTraceX data governance model.
    """

    st.markdown(
        f"<h3 style='color:{CYAN};'>Data Governance Responsibilities</h3>",
        unsafe_allow_html=True
    )

    actors = [

        (
            "👨‍🌾 Farmers",
            "Data contributors",
            "Should understand what information is collected, "
            "why it is collected and how it may be used."
        ),

        (
            "🌾 Aggregators",
            "Operational data stewards",
            "Maintain seed movement records within their authorised role."
        ),

        (
            "🏢 Seed companies",
            "Authorised data users",
            "Access information according to agreed permissions "
            "and legitimate purposes."
        ),

        (
            "⛓️ AgriTraceX",
            "Platform operator",
            "Supports validation, access controls, audit history "
            "and accountable data sharing."
        )

    ]

    for actor, role, explanation in actors:

        with st.expander(
            f"{actor} — {role}"
        ):

            st.write(explanation)

    st.info(
        "A blockchain ledger can preserve evidence of recorded events. "
        "It does not automatically establish data ownership, valid consent "
        "or permission to share personal information."
    )


# ============================================================
# 18. GOVERNANCE METRICS
# ============================================================

def governance_metrics(df):
    """
    Calculate governance indicators only where relevant
    dataset fields actually exist.

    Returns counts and coverage percentages.
    Does not treat a populated field as proof of valid consent.
    """

    dimensions = {

        "Consent": [
            "consent_status",
            "consent_approved"
        ],

        "Access permissions": [
            "access_permission",
            "permission_status"
        ],

        "Data ownership": [
            "data_owner",
            "ownership_status"
        ],

        "Data quality approval": [
            "data_quality_approved",
            "quality_approval_status"
        ],

        "Governance approval": [
            "governance_approved",
            "governance_status"
        ],

        "Integrity verification": [
            "integrity_verified",
            "verification_status"
        ]

    }

    results = {}

    for label, alternatives in dimensions.items():

        column = find_col(
            df,
            *alternatives
        )

        if column:

            results[label] = {

                "field": column,

                "available": True,

                "populated": populated_count(
                    df,
                    column
                ),

                "coverage": coverage_percentage(
                    df,
                    column
                )

            }

        else:

            results[label] = {

                "field": None,

                "available": False,

                "populated": 0,

                "coverage": 0.0

            }

    return results


# ============================================================
# 19. DATASET SUMMARY
# ============================================================

def dataset_summary(df):
    """
    Return a reusable summary of key seed-system indicators.
    """

    batch = find_col(df, "batch_id")
    crop = find_col(df, "crop_type")
    farmer = find_col(df, "farmer_id")
    producer = find_col(df, "producer_id")
    aggregator = find_col(df, "aggregator_id")
    transaction = find_col(df, "transaction_id")
    quantity = find_col(df, "initial_quantity_kg")

    total_quantity = (
        numbers(df, quantity).sum()
        if quantity else 0
    )

    return {

        "records": len(df),

        "batches": unique_count(df, batch),

        "crops": unique_count(df, crop),

        "farmers": unique_count(df, farmer),

        "producers": unique_count(df, producer),

        "aggregators": unique_count(df, aggregator),

        "transactions": unique_count(df, transaction),

        "initial_quantity_kg": float(
            total_quantity
        ),

        "completeness": overall_completeness(df)

    }


# ============================================================
# 20. SHARED FOOTER
# ============================================================

def show_footer():

    st.markdown(
        f"""
        <div style="
            text-align:center;
            color:{MUTED};
            font-size:12px;
            line-height:1.8;
            padding-top:30px;
        ">

            <strong style="
                color:{LIME};
                font-size:16px;
            ">
                AgriTraceX
            </strong>

            <br>

            Seed Traceability | Data Governance | Blockchain Innovation

            <br>

            Building more transparent, accountable and data-driven seed systems.

        </div>
        """,
        unsafe_allow_html=True
    )
