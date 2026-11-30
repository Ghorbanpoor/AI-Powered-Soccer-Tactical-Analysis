import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.spatial import Voronoi
from shapely.geometry import Polygon, box

PITCH = box(0, 0, 120, 80)

def _finite_voronoi_polygons(points, radius=300):
    """Reconstruct finite Voronoi regions for 2D points."""
    vor = Voronoi(points)
    new_regions = []
    new_vertices = vor.vertices.tolist()
    center = points.mean(axis=0)
    all_ridges = {}
    for (p1, p2), (v1, v2) in zip(vor.ridge_points, vor.ridge_vertices):
        all_ridges.setdefault(p1, []).append((p2, v1, v2))
        all_ridges.setdefault(p2, []).append((p1, v1, v2))

    for p1, region_index in enumerate(vor.point_region):
        vertices = vor.regions[region_index]
        if vertices and all(v >= 0 for v in vertices):
            new_regions.append(vertices)
            continue
        ridges = all_ridges.get(p1, [])
        new_region = [v for v in vertices if v >= 0]
        for p2, v1, v2 in ridges:
            if v1 >= 0 and v2 >= 0:
                continue
            v = v1 if v1 >= 0 else v2
            tangent = points[p2] - points[p1]
            norm = np.linalg.norm(tangent)
            if norm == 0:
                continue
            tangent = tangent / norm
            normal = np.array([-tangent[1], tangent[0]])
            midpoint = (points[p1] + points[p2]) / 2
            direction = np.sign(np.dot(midpoint - center, normal)) * normal
            far_point = vor.vertices[v] + direction * radius
            new_vertices.append(far_point.tolist())
            new_region.append(len(new_vertices) - 1)
        if not new_region:
            continue
        coords = np.asarray([new_vertices[v] for v in new_region])
        centroid = coords.mean(axis=0)
        angles = np.arctan2(coords[:,1] - centroid[1], coords[:,0] - centroid[0])
        new_region = [v for _, v in sorted(zip(angles, new_region))]
        new_regions.append(new_region)
    return new_regions, np.asarray(new_vertices)

class SoccerVoronoiAnalyzer:
    def __init__(self):
        self.pitch = PITCH

    def analyze_multiple_shots(self, tracking_df):
        results = []
        if tracking_df is None or tracking_df.empty:
            return results
        for shot_id, group in tracking_df.groupby("shot_id"):
            result = self.analyze_shot(group, shot_id)
            if result is not None:
                results.append(result)
        return results

    def analyze_shot(self, group, shot_id=None):
        data = group.copy()
        data = data.dropna(subset=["x","y"])
        data["x"] = data["x"].clip(0,120)
        data["y"] = data["y"].clip(0,80)
        # Remove duplicate coordinates; Voronoi requires unique points.
        data = data.drop_duplicates(subset=["x","y"]).reset_index(drop=True)
        if len(data) < 4:
            return None

        points = data[["x","y"]].to_numpy(dtype=float)
        try:
            regions, vertices = _finite_voronoi_polygons(points)
        except Exception:
            return None

        cells = []
        areas = []
        for i, region in enumerate(regions):
            poly = Polygon(vertices[region]).intersection(self.pitch)
            if poly.is_empty:
                area = 0.0
            else:
                area = float(poly.area)
            areas.append(area)
            cells.append(poly)

        data["area"] = areas
        data["area_percent"] = data["area"] / 9600 * 100

        attacking_mask = data["team_name"].astype(str).str.contains("هم‌تیمی|Teammate", case=False, regex=True)
        defending_mask = ~attacking_mask
        attacking_third = box(80, 0, 120, 80)
        attack_area = 0.0
        defend_area = 0.0
        for i, cell in enumerate(cells):
            if cell.is_empty:
                continue
            controlled = cell.intersection(attacking_third).area
            if bool(attacking_mask.iloc[i]):
                attack_area += controlled
            else:
                defend_area += controlled
        total_area = attack_area + defend_area
        attack_pct = 100 * attack_area / total_area if total_area else 0
        defend_pct = 100 * defend_area / total_area if total_area else 0

        fig = go.Figure()
        colors = ["#ef4444" if bool(v) else "#3b82f6" for v in attacking_mask]
        for i, cell in enumerate(cells):
            if cell.is_empty:
                continue
            geoms = [cell] if cell.geom_type == "Polygon" else list(getattr(cell, "geoms", []))
            for geom in geoms:
                if geom.geom_type != "Polygon":
                    continue
                x, y = geom.exterior.xy
                fig.add_trace(go.Scatter(
                    x=list(x), y=list(y), mode="lines",
                    fill="toself", fillcolor=colors[i], opacity=0.28,
                    line=dict(color=colors[i], width=1),
                    name="هم‌تیمی" if colors[i] == "#ef4444" else "حریف",
                    legendgroup="هم‌تیمی" if colors[i] == "#ef4444" else "حریف",
                    showlegend=(i == 0 or (i == len(cells)-1)),
                    hoverinfo="skip"
                ))
        fig.add_trace(go.Scatter(
            x=data["x"], y=data["y"], mode="markers+text",
            text=data["player_name"].astype(str), textposition="top center",
            marker=dict(size=10, color=colors, line=dict(color="white", width=1)),
            customdata=np.column_stack([data["team_name"], data["area"], data["area_percent"]]),
            hovertemplate="بازیکن: %{text}<br>تیم: %{customdata[0]}<br>مساحت کنترل: %{customdata[1]:.1f}<br>سهم زمین: %{customdata[2]:.1f}%<extra></extra>",
            name="بازیکنان"
        ))
        fig.add_vrect(x0=80, x1=120, fillcolor="yellow", opacity=0.07, line_width=0)
        fig.update_layout(
            title=f"نقشه مناطق تحت کنترل | موقعیت {shot_id}",
            xaxis=dict(range=[0,120], visible=False, scaleanchor="y", scaleratio=1),
            yaxis=dict(range=[0,80], visible=False),
            plot_bgcolor="#176b3a", paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=5,r=5,t=45,b=5), height=550,
            legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center")
        )
        line = "rgba(255,255,255,.85)"
        fig.update_layout(shapes=[
            dict(type="rect",x0=0,y0=0,x1=120,y1=80,line=dict(color=line,width=2)),
            dict(type="line",x0=60,y0=0,x1=60,y1=80,line=dict(color=line,width=2)),
            dict(type="circle",x0=49,y0=29,x1=71,y1=51,line=dict(color=line,width=2)),
            dict(type="rect",x0=0,y0=18,x1=18,y1=62,line=dict(color=line,width=2)),
            dict(type="rect",x0=102,y0=18,x1=120,y1=62,line=dict(color=line,width=2)),
        ])

        return {
            "shot_id": str(shot_id),
            "total_coverage": min(100.0, sum(areas) / 9600 * 100),
            "attacking_dominance": attack_pct,
            "defending_dominance": defend_pct,
            "player_areas": data[["player_name","team_name","x","y","area","area_percent","is_goalkeeper"]]
                if "is_goalkeeper" in data.columns else data[["player_name","team_name","x","y","area","area_percent"]],
            "figure": fig,
        }

    def get_summary_statistics(self, results):
        if not results:
            return {}
        return {
            "shots_analyzed": len(results),
            "mean_attacking_dominance": float(np.mean([r["attacking_dominance"] for r in results])),
            "mean_defending_dominance": float(np.mean([r["defending_dominance"] for r in results])),
            "mean_pitch_coverage": float(np.mean([r["total_coverage"] for r in results])),
        }
