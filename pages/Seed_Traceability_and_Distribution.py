
# pages/2_Seed_Traceability_and_Distribution.py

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
    show_explanation,
    trace_seed_batch,
    search_records
)


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Seed Traceability | AgriTraceX",
    page_icon="🚚",
    layout="wide"
)


# ============================================================
# 2. LOAD DATA AND APPLY FILTERS
# ============================================================

df = get_data()

if df is None or df.empty:
    st.error(
        "No seed traceability dataset is available. "
        "Please check your CSV file in the data folder."
    )
    st.stop()

data = global_filters(df, "traceability")

if data.empty:
    st.warning(
        "No records match the selected filters. "
        "Please adjust the filters in the sidebar."
    )
    st.stop()


# ============================================================
# 3. PAGE HEADER
# ============================================================

page_heading(
    "AgriTraceX | Seed Movement",
    "Seed Traceability & Distribution",
    "Follow seed batches through producers, aggregators, "
    "distribution channels and farmers. Examine dispatches, "
    "receipts, transaction history and recorded movement events."
)


# ============================================================
# 4. IDENTIFY DATASET COLUMNS
# ============================================================

batch = find_col(data, "batch_id")
transaction = find_col(data, "transaction_id")

crop = find_col(data, "crop_type")
variety = find_col(data, "variety_name")

dispatched = find_col(data, "quantity_dispatched_kg")
received = find_col(data, "quantity_received_kg")

channel = find_col(data, "distribution_channel")
event = find_col(data, "event_type")

event_date = find_col(
    data,
    "event_timestamp",
    "transaction_date"
)

sender = find_col(data, "sender_id")
receiver = find_col(data, "receiver_id")

producer = find_col(data, "producer_id")
aggregator = find_col(data, "aggregator_id")
farmer = find_col(data, "farmer_id")

record_hash = find_col(data, "record_hash")
previous_hash = find_col(
    data,
    "previous_event_hash",
    "previous_hash"
)

blockchain_reference = find_col(
    data,
    "blockchain_tx_reference",
    "cardano_tx_hash",
    "cardano_transaction_id"
)


# ============================================================
# 5. LOCAL HELPER FUNCTIONS
# ============================================================

def clean_category(column):
    """Prepare categorical values for charts."""

    if not column:
        return None

    return (
        data[column]
        .astype("string")
        .fillna("Not recorded")
        .str.strip()
        .replace("", "Not recorded")
    )


def numeric_values(column):
    """Convert a dataset column to numeric values."""

    if not column:
        return pd.Series(dtype="float64")

    return numbers(data, column)


def populated_percentage(column):
    """Calculate the percentage of populated values."""

    if not column or len(data) == 0:
        return 0

    values = data[column]

    populated = (
        values.notna()
        & values.astype(str).str.strip().ne("")
    )

    return populated.mean() * 100


def participant_chart(column, title, label, top_n=15):
    """Display the most frequently recorded participants."""

    if not column:
        st.info(f"{label} information is unavailable.")
        return

    chart_data = (
        clean_category(column)
        .value_counts()
        .head(top_n)
        .reset_index()
    )

    chart_data.columns = [label, "Records"]

    show_chart(
        px.bar(
            chart_data,
            x="Records",
            y=label,
            orientation="h",
            color="Records",
            title=title
        ).update_layout(
            yaxis={"categoryorder": "total ascending"}
        )
    )


# ============================================================
# 6. CALCULATE MOVEMENT STATISTICS
# ============================================================

total_batches = unique_count(data, batch)

total_transactions = unique_count(data, transaction)

dispatch_values = numeric_values(dispatched)

receipt_values = numeric_values(received)

dispatch_total = (
    dispatch_values.sum()
    if dispatched else 0
)

received_total = (
    receipt_values.sum()
    if received else 0
)

quantity_gap = dispatch_total - received_total

receipt_ratio = (
    received_total / dispatch_total * 100
    if dispatch_total > 0 else None
)

unique_senders = unique_count(data, sender)

unique_receivers = unique_count(data, receiver)


# ============================================================
# 7. KEY PERFORMANCE INDICATORS
# ============================================================

show_kpis([
    (
        "Seed batches",
        f"{total_batches:,}",
        "Distinct batch identifiers"
    ),
    (
        "Transactions",
        f"{total_transactions:,}",
        "Distinct transaction references"
    ),
    (
        "Dispatched quantity",
        f"{dispatch_total:,.1f} kg",
        "Total recorded dispatch quantity"
    ),
    (
        "Received quantity",
        f"{received_total:,.1f} kg",
        "Total recorded receipt quantity"
    )
])


# ============================================================
# 8. MOVEMENT RECONCILIATION OVERVIEW
# ============================================================

st.divider()

st.subheader("Movement reconciliation overview")

st.caption(
    "Compare recorded dispatch quantities against recorded "
    "receipt quantities. Differences are signals for investigation, "
    "not automatic evidence of seed loss."
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Dispatch minus receipt",
    f"{quantity_gap:,.1f} kg"
)

col2.metric(
    "Receipt-to-dispatch ratio",
    (
        f"{receipt_ratio:.1f}%"
        if receipt_ratio is not None
        else "Not available"
    )
)

col3.metric(
    "Distinct receivers",
    f"{unique_receivers:,}"
)

if quantity_gap > 0:
    st.warning(
        f"Recorded dispatch exceeds recorded receipt by "
        f"{quantity_gap:,.1f} kg. Review the relevant batch and "
        "transaction records."
    )

elif quantity_gap < 0:
    st.info(
        f"Recorded receipt exceeds recorded dispatch by "
        f"{abs(quantity_gap):,.1f} kg. Check whether the records "
        "cover matching transactions and periods."
    )

elif dispatch_total == 0 and received_total == 0:
    st.info(
        "No positive aggregate dispatch or receipt quantity "
        "is available for this selected view."
    )

else:
    st.success(
        "Aggregate recorded dispatch and receipt quantities match."
    )

st.caption(
    "This is an aggregate comparison. It does not establish that "
    "individual dispatch and receipt records are paired correctly."
)


# ============================================================
# 9. INTERACTIVE SEED BATCH TRACEABILITY
# ============================================================

st.divider()

st.subheader("Trace an individual seed batch")

st.caption(
    "Search for a seed batch and examine the recorded information "
    "associated with its production and subsequent movement events."
)

if batch:
    trace_seed_batch(data, "trace_page")
else:
    st.warning(
        "A batch ID field is required to use the seed batch "
        "traceability feature."
    )


# ============================================================
# 10. DISTRIBUTION CHANNELS AND EVENT TYPES
# ============================================================

st.divider()

st.subheader("Distribution channels and movement events")

col1, col2 = st.columns(2)


# Distribution channels

with col1:

    st.markdown("#### Distribution channels")

    if channel:

        channel_data = (
            clean_category(channel)
            .value_counts()
            .reset_index()
        )

        channel_data.columns = ["Channel", "Records"]

        show_chart(
            px.pie(
                channel_data,
                names="Channel",
                values="Records",
                hole=0.45,
                title="Records by distribution channel"
            )
        )

        st.caption(
            "Shows the distribution channels represented "
            "in the recorded seed movement data."
        )

    else:
        st.info("Distribution channel information is unavailable.")


# Event types

with col2:

    st.markdown("#### Recorded movement events")

    if event:

        event_data = (
            clean_category(event)
            .value_counts()
            .reset_index()
        )

        event_data.columns = ["Event", "Records"]

        show_chart(
            px.bar(
                event_data,
                x="Event",
                y="Records",
                color="Event",
                title="Recorded seed movement events",
                text="Records"
            )
        )

        st.caption(
            "Shows the types of activities represented "
            "in the seed movement records."
        )

    else:
        st.info("Event type information is unavailable.")


# ============================================================
# 11. DISPATCH VERSUS RECEIPT BY SEED BATCH
# ============================================================

st.divider()

st.subheader("Dispatch versus receipt by batch")

st.caption(
    "Compare quantities recorded as dispatched and received "
    "for individual seed batches."
)

if batch and (dispatched or received):

    movement = data[[batch]].copy()

    movement["_dispatch"] = (
        numeric_values(dispatched)
        if dispatched
        else float("nan")
    )

    movement["_received"] = (
        numeric_values(received)
        if received
        else float("nan")
    )

    movement = movement.dropna(subset=[batch])

    if not movement.empty:

        summary = (
            movement
            .groupby(batch, as_index=False)
            .agg(
                Dispatched=("_dispatch", lambda x: x.sum(min_count=1)),
                Received=("_received", lambda x: x.sum(min_count=1))
            )
        )

        summary["Difference (kg)"] = (
            summary["Dispatched"] - summary["Received"]
        )

        summary["Reconciliation status"] = "Balanced"

        summary.loc[
            summary["Difference (kg)"] > 0,
            "Reconciliation status"
        ] = "Dispatch exceeds receipt"

        summary.loc[
            summary["Difference (kg)"] < 0,
            "Reconciliation status"
        ] = "Receipt exceeds dispatch"

        summary["Dispatched"] = summary["Dispatched"].fillna(0)

        summary["Received"] = summary["Received"].fillna(0)

        summary = summary.sort_values(
            "Dispatched",
            ascending=False
        )

        # Display the top 30 batches for the visual comparison.

        chart_summary = summary.head(30)

        chart_data = chart_summary.melt(
            id_vars=batch,
            value_vars=["Dispatched", "Received"],
            var_name="Movement",
            value_name="Quantity (kg)"
        )

        show_chart(
            px.bar(
                chart_data,
                x=batch,
                y="Quantity (kg)",
                color="Movement",
                barmode="group",
                title="Top 30 batches by recorded movement",
                hover_data=[batch]
            ),
            height=450
        )

        st.caption(
            "Compares recorded dispatched and received quantities "
            "for the most active batches."
        )

        # Reconciliation status summary

        status_counts = (
            summary["Reconciliation status"]
            .value_counts()
            .reset_index()
        )

        status_counts.columns = ["Status", "Batches"]

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("#### Batch reconciliation status")

            show_chart(
                px.bar(
                    status_counts,
                    x="Status",
                    y="Batches",
                    color="Status",
                    title="Batches by reconciliation status"
                )
            )

        with col2:

            st.markdown("#### Batch reconciliation register")

            st.metric(
                "Batches with movement information",
                f"{len(summary):,}"
            )

            st.metric(
                "Batches with dispatch exceeding receipt",
                f"{(
                    summary['Reconciliation status']
                    == 'Dispatch exceeds receipt'
                ).sum():,}"
            )

            st.metric(
                "Batches with receipt exceeding dispatch",
                f"{(
                    summary['Reconciliation status']
                    == 'Receipt exceeds dispatch'
                ).sum():,}"
            )

        with st.expander("View complete batch reconciliation table"):

            st.dataframe(
                summary,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download batch reconciliation (CSV)",
                data=summary.to_csv(index=False).encode("utf-8"),
                file_name="AgriTraceX_Batch_Reconciliation.csv",
                mime="text/csv"
            )

    else:
        st.info(
            "No usable batch identifiers are available "
            "for reconciliation."
        )

else:
    st.info(
        "A batch ID and at least one movement quantity field "
        "are needed for batch-level movement analysis."
    )


# ============================================================
# 12. SENDER AND RECEIVER PARTICIPATION
# ============================================================

st.divider()

st.subheader("Seed movement participants")

st.caption(
    "Examine the participants recorded as sending and receiving "
    "seed within the distribution network."
)

col1, col2 = st.columns(2)


with col1:

    st.markdown("#### Recorded senders")

    participant_chart(
        sender,
        "Top recorded seed senders",
        "Sender ID"
    )


with col2:

    st.markdown("#### Recorded receivers")

    participant_chart(
        receiver,
        "Top recorded seed receivers",
        "Receiver ID"
    )


# ============================================================
# 13. PRODUCER AND AGGREGATOR REPRESENTATION
# ============================================================

st.divider()

st.subheader("Producer and aggregator participation")

col1, col2 = st.columns(2)


with col1:

    st.markdown("#### Seed producer representation")

    participant_chart(
        producer,
        "Recorded seed producers",
        "Producer ID"
    )


with col2:

    st.markdown("#### Aggregator representation")

    participant_chart(
        aggregator,
        "Recorded seed aggregators",
        "Aggregator ID"
    )


# ============================================================
# 14. MOVEMENT TIMELINE
# ============================================================

st.divider()

st.subheader("Seed movement timeline")

st.caption(
    "Explore the recorded movement quantities over time "
    "using transaction or event dates."
)

if event_date:

    timeline = data.copy()

    timeline["_date"] = dates(timeline, event_date)

    timeline["_dispatch"] = (
        numeric_values(dispatched)
        if dispatched else pd.Series(
            float("nan"),
            index=data.index
        )
    )

    timeline["_received"] = (
        numeric_values(received)
        if received else pd.Series(
            float("nan"),
            index=data.index
        )
    )

    timeline = timeline.dropna(subset=["_date"])

    if not timeline.empty:

        timeline["_month"] = (
            timeline["_date"]
            .dt.to_period("M")
            .astype(str)
        )

        monthly = (
            timeline
            .groupby("_month", as_index=False)
            .agg(
                Dispatched=("_dispatch", lambda x: x.sum(min_count=1)),
                Received=("_received", lambda x: x.sum(min_count=1))
            )
        )

        chart_data = monthly.melt(
            id_vars="_month",
            value_vars=["Dispatched", "Received"],
            var_name="Movement",
            value_name="Quantity (kg)"
        )

        show_chart(
            px.line(
                chart_data,
                x="_month",
                y="Quantity (kg)",
                color="Movement",
                markers=True,
                title="Monthly recorded seed movement"
            )
        )

        st.caption(
            "Shows monthly dispatch and receipt quantities based "
            "on the available recorded event dates."
        )

        with st.expander("View monthly movement summary"):

            st.dataframe(
                monthly.rename(
                    columns={"_month": "Month"}
                ),
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info(
            "No valid transaction or event dates are available."
        )

else:
    st.info(
        "An event timestamp or transaction date is required "
        "to display the movement timeline."
    )


# ============================================================
# 15. TRACEABILITY REFERENCE COVERAGE
# ============================================================

st.divider()

st.subheader("Traceability reference coverage")

st.caption(
    "Assess whether essential identifiers and references "
    "are available for connecting seed movement events."
)

reference_fields = [
    ("Batch ID", batch),
    ("Transaction ID", transaction),
    ("Sender ID", sender),
    ("Receiver ID", receiver),
    ("Event date", event_date),
    ("Record hash", record_hash),
    ("Previous event hash", previous_hash),
    ("Blockchain transaction reference", blockchain_reference)
]

coverage_rows = []

for label, column in reference_fields:

    if column:

        coverage_rows.append({
            "Reference": label,
            "Available": round(
                populated_percentage(column),
                1
            ),
            "Missing": round(
                100 - populated_percentage(column),
                1
            )
        })

if coverage_rows:

    coverage_data = pd.DataFrame(coverage_rows)

    chart_data = coverage_data.melt(
        id_vars="Reference",
        value_vars=["Available", "Missing"],
        var_name="Data status",
        value_name="Percentage"
    )

    show_chart(
        px.bar(
            chart_data,
            x="Reference",
            y="Percentage",
            color="Data status",
            barmode="stack",
            range_y=[0, 100],
            title="Availability of traceability references",
            text_auto=".1f"
        )
    )

    with st.expander("View traceability reference coverage table"):

        st.dataframe(
            coverage_data,
            use_container_width=True,
            hide_index=True
        )

else:
    st.info(
        "No recognised traceability reference fields "
        "were found in the dataset."
    )


# ============================================================
# 16. TRANSACTION SEARCH AND REGISTER
# ============================================================

st.divider()

st.subheader("Searchable seed transaction register")

st.caption(
    "Search and inspect recorded transaction information "
    "using the available batch and transaction references."
)

search_records(data, "trace_transactions")


# ============================================================
# 17. MOVEMENT DATA REGISTER
# ============================================================

st.divider()

st.subheader("Seed movement register")

register_columns = [
    batch,
    crop,
    variety,
    transaction,
    event,
    sender,
    receiver,
    producer,
    aggregator,
    farmer,
    channel,
    event_date,
    dispatched,
    received,
    record_hash,
    previous_hash,
    blockchain_reference
]

register_columns = list(dict.fromkeys([
    column for column in register_columns if column
]))

if register_columns:

    register = data[register_columns].copy()

    st.dataframe(
        register,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="Download seed movement register (CSV)",
        data=register.to_csv(index=False).encode("utf-8"),
        file_name="AgriTraceX_Seed_Movement_Register.csv",
        mime="text/csv"
    )

else:
    st.info("No seed movement register fields were found.")


# ============================================================
# 18. DATA INTERPRETATION AND BLOCKCHAIN FOUNDATION
# ============================================================

show_explanation(
    "Seed traceability and distribution",

    "This page follows recorded seed movements through batch IDs, "
    "transaction IDs, sender and receiver identifiers, event dates, "
    "dispatch quantities, receipt quantities and distribution channels.",

    "A traceability system needs to establish where a seed batch "
    "originated, who handled it, where it moved and what quantity "
    "was reported at each stage. Comparing dispatch and receipt "
    "records helps identify transactions that may require investigation.",

    "Validated movement events can be represented as separate "
    "ledger events. Events can refer to the same batch ID and "
    "be linked through transaction references and previous-event "
    "hash references. Cardano registration requires a separate "
    "submission and confirmation process. A populated transaction "
    "reference in this CSV is not proof of on-chain confirmation."
)


# ============================================================
# 19. PAGE FOOTER
# ============================================================

st.caption(
    "AgriTraceX | Seed Traceability & Distribution | "
    "Movement statistics are calculated from the selected dataset."
)
