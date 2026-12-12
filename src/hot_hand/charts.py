"""Shared chart builders used by both the dashboard and offline report."""
import numpy as np
import plotly.graph_objects as go

NAVY = "#17243B"
GOLD = "#C99326"
TEAL = "#227D83"
PAPER = "#F8F7F3"


def style(fig, title, height=390):
    fig.update_layout(title=dict(text=title, font=dict(size=19)), height=height,
        paper_bgcolor=PAPER, plot_bgcolor=PAPER,
        font=dict(family="Arial, sans-serif", color=NAVY),
        margin=dict(l=50, r=25, t=65, b=55),
        legend=dict(orientation="h", y=1.12), hovermode="closest")
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#E3E4DF", zeroline=False)
    return fig


def streak_chart(table):
    fig = go.Figure(go.Bar(x=table.prior_makes, y=table.fg_pct * 100,
        text=[f"{p:.1%}<br>{n} attempts" for p, n in zip(table.fg_pct, table.attempts)],
        textposition="outside", marker_color=[NAVY, NAVY, GOLD, GOLD],
        hovertemplate="Prior makes: %{x}<br>FG%: %{y:.1f}%<extra></extra>"))
    fig.update_yaxes(title="Field-goal percentage", range=[0, max(65, table.fg_pct.max()*100+15)])
    fig.update_xaxes(title="Consecutive makes before this attempt", type="category")
    return style(fig, "What happened after a streak?")


def simulation_chart(values, observed, title):
    fig = go.Figure(go.Histogram(x=values * 100, nbinsx=50, marker_color=TEAL,
        opacity=.85, hovertemplate="Effect: %{x:.1f} pp<br>Simulations: %{y}<extra></extra>"))
    fig.add_vline(x=observed * 100, line_color=GOLD, line_width=3,
        annotation_text=f"Observed {observed*100:+.1f} pp", annotation_position="top right")
    fig.update_xaxes(title="FG% after streak − other eligible FG% (percentage points)")
    fig.update_yaxes(title="Simulated seasons")
    return style(fig, title)


def shot_chart(df):
    fig = go.Figure()
    for outcome, color, symbol, name in [(0, "#A6ACB5", "x", "Miss"), (1, TEAL, "circle", "Make")]:
        subset = df.loc[df.made.eq(outcome)]
        fig.add_trace(go.Scatter(x=subset.x, y=subset.y, mode="markers", name=name,
            marker=dict(color=color, symbol=symbol, size=6, opacity=.55),
            customdata=subset[["game_date", "distance"]].to_numpy(),
            hovertemplate="%{customdata[0]}<br>%{customdata[1]} ft<extra>%{fullData.name}</extra>"))
    lines = [([-25, 25, 25, -25, -25], [0, 0, 47, 47, 0]),
             ([-8, -8, 8, 8], [0, 19, 19, 0]), ([-3, 3], [4, 4])]
    arc_angle = np.arccos(22 / 23.75)
    arc_end = 5.25 + np.sqrt(23.75**2 - 22**2)
    lines.extend([([-22, -22], [0, arc_end]), ([22, 22], [0, arc_end])])
    theta = np.linspace(arc_angle, np.pi - arc_angle, 150)
    lines.append((23.75*np.cos(theta), 5.25+23.75*np.sin(theta)))
    for radius, y in [(.75, 5.25), (6, 19)]:
        theta = np.linspace(0, 2*np.pi, 100)
        lines.append((radius*np.cos(theta), y+radius*np.sin(theta)))
    for x, y in lines:
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=NAVY, width=1.2),
                                showlegend=False, hoverinfo="skip"))
    maximum = max(47, float(df.y.max()) + 2) if len(df) else 47
    fig.update_xaxes(range=[-27, 27], visible=False, constrain="domain")
    fig.update_yaxes(range=[-2, maximum], visible=False, scaleanchor="x", scaleratio=1)
    return style(fig, "Where the attempts came from", height=530)


def calibration_chart(table):
    fig = go.Figure(go.Scatter(x=table.predicted*100, y=table.actual*100,
        mode="markers+lines", marker=dict(color=TEAL, size=11),
        customdata=table.attempts,
        hovertemplate="Predicted %{x:.1f}%<br>Actual %{y:.1f}%<br>%{customdata} attempts<extra></extra>"))
    fig.add_trace(go.Scatter(x=[0, 100], y=[0, 100], mode="lines",
        line=dict(color="#A6ACB5", dash="dash"), showlegend=False, hoverinfo="skip"))
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title="Predicted make probability (%)", range=[0, 100])
    fig.update_yaxes(title="Observed make percentage (%)", range=[0, 100])
    return style(fig, "Does the location model predict sensible probabilities?")
