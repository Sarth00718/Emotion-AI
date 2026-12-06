import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from .. import config


def _show(figure, key, height=320):
    figure.update_layout(template="plotly_dark", height=height, margin=dict(l=8, r=8, t=44, b=8),
                         paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                         legend=dict(orientation="h", y=-0.2), legend_title_text="")
    st.plotly_chart(figure, width="stretch", key=key, config={"displayModeBar": False})


def distribution(frame, key):
    counts = frame["expression"].value_counts().rename_axis("expression").reset_index(name="faces")
    _show(px.pie(counts, names="expression", values="faces", hole=.55, title="Emotion distribution",
                 color="expression", color_discrete_map=config.EMOTION_COLORS), key)


def frequency(frame, key):
    counts = frame["expression"].value_counts().reindex(config.EMOTIONS, fill_value=0)
    figure = px.bar(x=counts.index, y=counts.values, color=counts.index, title="Faces per expression",
                    color_discrete_map=config.EMOTION_COLORS, labels={"x": "", "y": "Faces"})
    figure.update_layout(showlegend=False)
    _show(figure, key)


def trend(data, key, title="Emotion trend"):
    figure = px.line(data, x="bucket", y="faces", color="expression", markers=True, title=title,
                     color_discrete_map=config.EMOTION_COLORS, labels={"bucket": "", "faces": "Faces"})
    figure.update_xaxes(tickformat="%d %b")
    _show(figure, key)


def confidence(frame, key):
    data = frame.groupby("expression")["confidence"].mean().mul(100).reset_index()
    figure = px.bar(data, x="expression", y="confidence", color="expression", title="Average confidence (%)",
                    color_discrete_map=config.EMOTION_COLORS, labels={"expression": "", "confidence": "%"})
    figure.update_layout(showlegend=False, yaxis_range=[0, 100])
    _show(figure, key)


def activity(data, key, title):
    """data: DataFrame with 'date' and 'sessions'."""
    figure = px.bar(data, x="date", y="sessions", title=title, labels={"date": "", "sessions": "Sessions"})
    figure.update_traces(marker_color="#00D4FF")
    figure.update_xaxes(tickformat="%d %b")
    _show(figure, key)


def timeline(frame, key):
    data = frame.groupby(["session_id", "time", "source"]).size().reset_index(name="faces")
    _show(px.scatter(data, x="time", y="faces", color="source", title="Detection activity timeline",
                     labels={"time": "", "faces": "Faces in scan"},
                     color_discrete_map={"webcam": "#00D4FF", "upload": "#8B5CF6"}), key)


def scores(face, key):
    figure = px.bar(x=[face["scores"][e] * 100 for e in config.EMOTIONS], y=config.EMOTIONS, orientation="h",
                    color=config.EMOTIONS, color_discrete_map=config.EMOTION_COLORS, labels={"x": "%", "y": ""})
    figure.update_layout(showlegend=False, xaxis_range=[0, 100])
    figure.update_yaxes(autorange="reversed")
    _show(figure, key, height=260)


def radar(face, key):
    """Interactive polar radar chart for a face's 7 expression scores."""
    labels = [e.title() for e in config.EMOTIONS]
    values = [round(face["scores"][e] * 100, 1) for e in config.EMOTIONS]
    color = config.EMOTION_COLORS.get(face["dominant"], "#00D4FF")
    figure = go.Figure(go.Scatterpolar(
        r=values + [values[0]],
        theta=labels + [labels[0]],
        fill="toself",
        line=dict(color=color, width=2),
        fillcolor=color,
        opacity=0.35,
    ))
    figure.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0, 100], showticklabels=False, gridcolor="rgba(255,255,255,0.12)"),
            angularaxis=dict(gridcolor="rgba(255,255,255,0.12)"),
        ),
        showlegend=False,
    )
    _show(figure, key, height=260)
