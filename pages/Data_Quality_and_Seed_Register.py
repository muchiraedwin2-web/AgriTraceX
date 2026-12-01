
# pages/5_Data_Quality_and_Seed_Register.py

import streamlit as st
import pandas as pd
import plotly.express as px

from agritracex_utils import (
    get_data,
    find_col,
    numbers,
    global_filters,
    page_heading,
    show_kpis,
    show_chart,
    overall_completeness,
    completeness_by_column,
    duplicate_batch_count,
    search_records,
    show_explanation
)


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Data Quality | AgriTraceX",
    page_icon="📋",
    layout="wide"
)


# ============================================================
# 2. LOAD THE AGRITRACEX DATASET
# ============================================================

df = get_data()

if df is None or df.empty:
    st.error(
        "No AgriTraceX records were found. "
        "Check that your CSV file is available in the data folder."
    )
    st.stop()

data = global_filters(df, "quality")

if data is None or data.empty:
    st.warning(
        "No records match the current filters. "
        "Adjust your dashboard filters to continue."
    )
    st.stop()


# ============================================================
# 3. PAGE INTRODUCTION
# ============================================================

page_heading(
    "AgriTraceX | Data Quality",
    "Data Quality & Seed Register",
    "Evaluate the completeness, consistency and reliability of "
    "seed-system records. Identify missing information, duplicate "
    "records, quantity discrepancies and validation issues before "
    "records are used for traceability or prepared for Cardano."
)


# ============================================================
# 4. IDENTIFY DATASET COLUMNS
#    Alternative names are supported where possible.
# ============================================================

batch = find_col(
    data, "batch_id", "lot_no", "lot_number"
)

transaction = find_col(
    data, "transaction_id", "record_id"
)

crop = find_col(
    data, "crop_type", "crop"
)

variety = find_col(
    data, "variety_name", "variety"
)

category = find_col(
    data, "seed_category", "seed_class"
)

producer = find_col(
    data, "producer_id", "producer_name"
)

farmer = find_col(
    data, "farmer_id", "farmer_code"
)

dispatched = find_col(
    data, "quantity_dispatched_kg", "dispatched_quantity_kg"
)

received = find_col(
    data, "quantity_received_kg", "received_quantity_kg"
)

initial_quantity = find_col(
    data, "initial_quantity_kg", "production_quantity_kg"
)

germination = find_col(
    data, "germination_rate", "germination_percentage"
)

certification = find_col(
    data, "certification_status", "certification_result"
)

production_date = find_col(
    data, "production_date", "date_of_production"
)

transaction_date = find_col(
    data, "transaction_date", "event_timestamp", "event_date"
)

consent = find_col(
    data, "consent_approved", "consent_status", "farmer_consent"
)

quality_approval = find_col(
    data, "data_quality_approved", "data_quality_status"
)

governance_approval = find_col(
    data, "governance_approved", "governance_status"
)


# ============================================================
# 5. HELPER FUNCTIONS
# ============================================================

def missing_mask(series):
    """
    Identify missing values, including empty strings and
    common text representations of missing data.
    """

    text_values = series.astype("string").str.strip()

    return (
        series.isna()
        | text_values.str.casefold().isin(
            ["", "nan", "none", "null", "n/a", "na", "not recorded"]
        ).fillna(False)
    )


def count_populated(column):
    """Count genuinely populated values in a dataset column."""

    if not column:
        return 0

    return int((~missing_mask(data[column])).sum())


def positive_status_count(column):
    """
    Count explicitly positive approval or verification labels.
    Unknown and blank values are not treated as approved.
    """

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
        "accepted"
    ]

    values = (
        data[column]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    return int(values.isin(positive_values).sum())


def numeric_values(column):
    """Convert a dataset field to numeric values."""

    if not column:
        return pd.Series(index=data.index, dtype="float64")

    return numbers(data, column)


def status_distribution(column, title, label):
    """Display a distribution of recorded status values."""

    if not column:
        st.info(f"The dataset does not contain a {label} field.")
        return

    values = (
        data[column]
        .fillna("Not recorded")
        .astype(str)
        .str.strip()
    )

    values = values.replace(
        ["", "nan", "None", "null"],
        "Not recorded"
    )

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


def quality_check_row(check, affected, description):
    """Create a standardised quality-check result."""

    return {
        "Quality check": check,
        "Affected records": int(affected),
        "Description": description
    }


# ============================================================
# 6. DATA QUALITY SUMMARY
# ============================================================

completeness = overall_completeness(data)

duplicate_rows = int(data.duplicated().sum())

duplicate_batches = duplicate_batch_count(data)

missing_cells = int(
    sum(missing_mask(data[column]).sum() for column in data.columns)
)

total_cells = len(data) * len(data.columns)

populated_cells = total_cells - missing_cells

# Calculate completeness consistently, including blank strings.
calculated_completeness = (
    (populated_cells / total_cells) * 100
    if total_cells > 0 else 0
)

show_kpis([
    (
        "Seed records",
        f"{len(data):,}",
        "Rows in the selected dataset view"
    ),
    (
        "Data completeness",
        f"{calculated_completeness:.1f}%",
        "Percentage of populated cells, including blank checks"
    ),
    (
        "Duplicate rows",
        f"{duplicate_rows:,}",
        "Rows identical across all dataset columns"
    ),
    (
        "Repeated batch IDs",
        f"{duplicate_batches:,}",
        "Repeated non-empty seed batch identifiers"
    )
])

metric1, metric2, metric3 = st.columns(3)

with metric1:
    st.metric(
        "Missing data cells",
        f"{missing_cells:,}",
        help="Counts empty, null and common missing-value entries."
    )

with metric2:
    st.metric(
        "Total dataset cells",
        f"{total_cells:,}",
        help="Number of rows multiplied by number of columns."
    )

with metric3:
    st.metric(
        "Populated dataset cells",
        f"{populated_cells:,}",
        help="Cells containing a recorded value."
    )

st.caption(
    "Data completeness measures whether information is present. "
    "It does not establish that the information is correct."
)

st.divider()


# ============================================================
# 7. FIELD COMPLETENESS ANALYSIS
# ============================================================

st.subheader("Data Completeness by Field")

left, right = st.columns(2)

with left:

    st.markdown("**Percentage of populated values**")

    completeness_data = completeness_by_column(data)

    if completeness_data is not None and not completeness_data.empty:

        show_chart(
            px.bar(
                completeness_data,
                x="Completeness (%)",
                y="Field",
                orientation="h",
                color="Completeness (%)",
                range_x=[0, 100],
                title="Completeness of dataset fields",
                hover_data=["Completeness (%)"]
            ),
            height=540
        )

        st.caption(
            "Fields with lower completeness may need additional "
            "data collection or correction."
        )

    else:
        st.info("No completeness information could be calculated.")


with right:

    st.markdown("**Missing values by field**")

    missing_data = pd.DataFrame({
        "Field": data.columns,
        "Missing values": [
            int(missing_mask(data[column]).sum())
            for column in data.columns
        ]
    })

    missing_data = (
        missing_data[
            missing_data["Missing values"] > 0
        ]
        .sort_values("Missing values", ascending=True)
    )

    if not missing_data.empty:

        show_chart(
            px.bar(
                missing_data,
                x="Missing values",
                y="Field",
                orientation="h",
                color="Missing values",
                title="Missing values across dataset fields"
            ),
            height=540
        )

    else:
        st.success(
            "No missing or blank values were detected "
            "in the selected dataset view."
        )

st.divider()


# ============================================================
# 8. IMPORTANT FIELD COVERAGE
# ============================================================

st.subheader("Seed Record Information Coverage")

important_fields = {
    "Seed batch ID": batch,
    "Crop type": crop,
    "Variety name": variety,
    "Seed category": category,
    "Producer information": producer,
    "Farmer information": farmer,
    "Initial quantity": initial_quantity,
    "Germination rate": germination,
    "Certification status": certification,
    "Production date": production_date,
    "Transaction ID": transaction
}

coverage_rows = []

for label, column in important_fields.items():

    if column:

        available = count_populated(column)

        coverage_rows.append({
            "Information category": label,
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
            x="Information category",
            y="Coverage (%)",
            color="Information category",
            range_y=[0, 100],
            title="Coverage of important seed information"
        ),
        height=430
    )

    with st.expander("View field coverage details"):
        st.dataframe(
            coverage_data,
            use_container_width=True,
            hide_index=True
        )

else:
    st.info("No recognised seed information fields were found.")

st.caption(
    "This section identifies whether important seed production, "
    "certification and traceability information has been captured."
)

st.divider()


# ============================================================
# 9. DUPLICATE RECORD AND BATCH IDENTIFICATION
# ============================================================

st.subheader("Duplicate Records and Batch Identification")

left, right = st.columns(2)

with left:

    st.markdown("**Exact duplicate records**")

    st.metric(
        "Identical rows",
        f"{duplicate_rows:,}"
    )

    st.caption(
        "An exact duplicate is a row whose values match another "
        "row across all dataset columns."
    )

    if duplicate_rows > 0:

        duplicate_data = data[
            data.duplicated(keep=False)
        ]

        with st.expander("Inspect identical records"):
            st.dataframe(
                duplicate_data,
                use_container_width=True,
                hide_index=True
            )

    else:
        st.success("No exact duplicate rows were detected.")


with right:

    st.markdown("**Repeated seed batch identifiers**")

    st.metric(
        "Repeated batch IDs",
        f"{duplicate_batches:,}"
    )

    st.caption(
        "A batch ID may appear multiple times because the same batch "
        "can have several legitimate transactions or movement events."
    )

    if batch:

        batch_counts = (
            data[batch]
            .dropna()
            .astype(str)
            .str.strip()
        )

        batch_counts = batch_counts[
            batch_counts != ""
        ].value_counts()

        repeated = (
            batch_counts[batch_counts > 1]
            .rename_axis("Batch ID")
            .reset_index(name="Number of records")
        )

        if not repeated.empty:

            with st.expander("Inspect repeated batch IDs"):
                st.dataframe(
                    repeated,
                    use_container_width=True,
                    hide_index=True
                )

        else:
            st.success("No repeated non-empty batch IDs were detected.")

    else:
        st.info("No batch ID field was found.")

st.divider()


# ============================================================
# 10. DISPATCH AND RECEIPT RECONCILIATION
# ============================================================

st.subheader("Dispatch and Receipt Reconciliation")

st.caption(
    "Compare recorded seed quantities dispatched and received "
    "to identify discrepancies that may require investigation."
)

if batch and dispatched and received:

    reconciliation = data.copy()

    reconciliation["_dispatched"] = numeric_values(dispatched)

    reconciliation["_received"] = numeric_values(received)

    reconciliation = reconciliation.dropna(
        subset=["_dispatched", "_received"]
    )

    if not reconciliation.empty:

        summary = (
            reconciliation
            .groupby(batch, as_index=False)
            .agg(
                Dispatched=("_dispatched", "sum"),
                Received=("_received", "sum"),
                Movement_records=("_dispatched", "count")
            )
        )

        summary["Difference (kg)"] = (
            summary["Dispatched"] - summary["Received"]
        )

        summary["Reconciliation status"] = summary[
            "Difference (kg)"
        ].apply(
            lambda value:
            "Balanced" if abs(value) < 0.000001
            else "Dispatch exceeds receipt" if value > 0
            else "Receipt exceeds dispatch"
        )

        summary = summary.sort_values(
            "Difference (kg)",
            ascending=False
        )

        # Reconciliation summary metrics.
        balanced = int(
            (summary["Reconciliation status"] == "Balanced").sum()
        )

        dispatch_excess = int(
            (
                summary["Reconciliation status"]
                == "Dispatch exceeds receipt"
            ).sum()
        )

        receipt_excess = int(
            (
                summary["Reconciliation status"]
                == "Receipt exceeds dispatch"
            ).sum()
        )

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric("Balanced batches", f"{balanced:,}")

        with c2:
            st.metric(
                "Dispatch exceeds receipt",
                f"{dispatch_excess:,}"
            )

        with c3:
            st.metric(
                "Receipt exceeds dispatch",
                f"{receipt_excess:,}"
            )

        st.markdown("**Quantity difference by seed batch**")

        chart_data = summary.head(30)

        show_chart(
            px.bar(
                chart_data,
                x=batch,
                y="Difference (kg)",
                color="Reconciliation status",
                hover_data=[
                    "Dispatched",
                    "Received",
                    "Movement_records"
                ],
                title="Dispatch minus receipt by batch (top 30)"
            ),
            height=450
        )

        st.caption(
            "Positive values indicate that recorded dispatch exceeds "
            "receipt. Negative values indicate that recorded receipt "
            "exceeds dispatch. A discrepancy is a review flag, not "
            "automatic evidence of physical seed loss."
        )

        with st.expander("View complete reconciliation register"):

            st.dataframe(
                summary,
                use_container_width=True,
                hide_index=True
            )

            csv_data = summary.to_csv(index=False).encode("utf-8")

            st.download_button(
                label="Download reconciliation CSV",
                data=csv_data,
                file_name="AgriTraceX_Reconciliation.csv",
                mime="text/csv"
            )

    else:
        st.info(
            "No valid numeric dispatch and receipt quantities "
            "were available for reconciliation."
        )

else:
    st.info(
        "Reconciliation requires batch ID, dispatched quantity "
        "and received quantity fields."
    )

st.divider()


# ============================================================
# 11. NUMERIC DATA VALIDATION
# ============================================================

st.subheader("Seed Quantity and Germination Validation")

validation_rows = []

# Initial quantity validation.
if initial_quantity:

    quantity_values = numeric_values(initial_quantity)

    negative_quantity = int(
        (quantity_values < 0).sum()
    )

    missing_quantity = int(
        quantity_values.isna().sum()
    )

    validation_rows.append(
        quality_check_row(
            "Negative initial quantities",
            negative_quantity,
            "Initial seed quantities below zero."
        )
    )

    validation_rows.append(
        quality_check_row(
            "Unusable initial quantity values",
            missing_quantity,
            "Blank or non-numeric initial quantity values."
        )
    )


# Germination validation.
if germination:

    germination_values = numeric_values(germination)

    # This check assumes germination values are expressed
    # as percentages from 0 to 100.
    invalid_germination = int(
        (
            (germination_values < 0)
            | (germination_values > 100)
        ).sum()
    )

    validation_rows.append(
        quality_check_row(
            "Germination outside 0–100%",
            invalid_germination,
            "Values outside the expected percentage range."
        )
    )


# Dispatch and receipt validation.
if dispatched:

    dispatch_values = numeric_values(dispatched)

    negative_dispatch = int(
        (dispatch_values < 0).sum()
    )

    validation_rows.append(
        quality_check_row(
            "Negative dispatch quantities",
            negative_dispatch,
            "Dispatched seed quantities below zero."
        )
    )

if received:

    received_values = numeric_values(received)

    negative_receipt = int(
        (received_values < 0).sum()
    )

    validation_rows.append(
        quality_check_row(
            "Negative receipt quantities",
            negative_receipt,
            "Received seed quantities below zero."
        )
    )


if validation_rows:

    validation_data = pd.DataFrame(validation_rows)

    show_chart(
        px.bar(
            validation_data,
            x="Quality check",
            y="Affected records",
            color="Quality check",
            title="Records requiring numeric validation"
        ),
        height=400
    )

    st.dataframe(
        validation_data,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "These are rule-based checks. They identify values requiring "
        "review; they do not automatically correct the source data."
    )

else:

    st.info(
        "No recognised numeric quantity or germination fields "
        "were found for validation."
    )

st.divider()


# ============================================================
# 12. CERTIFICATION AND GOVERNANCE STATUS
# ============================================================

st.subheader("Certification and Governance Data Quality")

left, right = st.columns(2)

with left:

    st.markdown("**Seed certification status**")

    status_distribution(
        certification,
        "Recorded certification status",
        "Certification status"
    )

    st.caption(
        "Shows certification labels captured in the seed register. "
        "It does not independently verify certificates with the "
        "issuing authority."
    )


with right:

    st.markdown("**Data governance approval status**")

    governance_fields = [
        ("Farmer consent", consent),
        ("Data quality approval", quality_approval),
        ("Governance approval", governance_approval)
    ]

    governance_rows = []

    for label, column in governance_fields:

        if column:

            governance_rows.append({
                "Governance field": label,
                "Recorded values": count_populated(column),
                "Positive indicators": positive_status_count(column),
                "Missing values": len(data) - count_populated(column)
            })

    if governance_rows:

        governance_data = pd.DataFrame(governance_rows)

        show_chart(
            px.bar(
                governance_data,
                x="Governance field",
                y="Positive indicators",
                color="Governance field",
                title="Recorded positive governance indicators"
            ),
            height=350
        )

        with st.expander("View governance field coverage"):
            st.dataframe(
                governance_data,
                use_container_width=True,
                hide_index=True
            )

    else:

        st.info(
            "No consent or governance approval fields "
            "were found in the selected dataset."
        )

st.caption(
    "These are recorded indicators, not independent legal or "
    "operational confirmation of consent and approval."
)

st.divider()


# ============================================================
# 13. INTERACTIVE SEED REGISTER AND SEARCH
# ============================================================

st.subheader("Interactive Seed Register")

st.write(
    "Search and inspect individual seed records. "
    "Use the register to investigate incomplete records, "
    "batch identifiers and traceability information."
)

search_records(data, "quality_register")


# ============================================================
# 14. DATA QUALITY AND BLOCKCHAIN EXPLANATION
# ============================================================

show_explanation(
    "Data quality and seed register",

    "This page evaluates missing information, field completeness, "
    "duplicate records, repeated batch identifiers, quantity "
    "reconciliation, numeric validation and governance indicators.",

    "Blockchain records are difficult to correct once registered. "
    "AgriTraceX therefore needs to identify incomplete or inconsistent "
    "information before preparing records for ledger submission. "
    "Validation helps reduce the risk of preserving incorrect data.",

    "The long-term objective is to establish a data-quality control "
    "workflow. Records that fail required checks can be flagged for "
    "review, corrected through an accountable process and approved "
    "before they are prepared for Cardano registration."
)


# ============================================================
# 15. IMPORTANT DATA QUALITY NOTICE
# ============================================================

st.info(
    "Important: Data completeness is not the same as data accuracy. "
    "A record can be complete but inaccurate, or accurate but "
    "incomplete. Repeated batch IDs may represent legitimate seed "
    "movement events. Quantity differences require investigation "
    "before conclusions about physical losses are made."
)


# ============================================================
# 16. PAGE FOOTER
# ============================================================

st.caption(
    "AgriTraceX | Data Quality, Seed Register and Validation"
)
