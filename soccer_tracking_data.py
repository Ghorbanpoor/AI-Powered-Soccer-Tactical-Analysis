import pandas as pd

def get_available_matches():
    """Fetch the public StatsBomb open-data match catalogue."""
    from statsbombpy import sb
    competitions = sb.competitions()
    rows = []
    for _, comp in competitions.iterrows():
        try:
            matches = sb.matches(
                competition_id=int(comp["competition_id"]),
                season_id=int(comp["season_id"])
            )
            if matches is None or matches.empty:
                continue
            for _, match in matches.iterrows():
                rows.append({
                    "match_id": int(match["match_id"]),
                    "competition_name": comp.get("competition_name", ""),
                    "season_name": comp.get("season_name", ""),
                    "home_team": match.get("home_team", ""),
                    "away_team": match.get("away_team", ""),
                    "match_date": match.get("match_date", ""),
                })
        except Exception:
            continue
    return pd.DataFrame(rows)

def get_soccer_tracking_data(match_id: int) -> pd.DataFrame:
    """
    Extract player coordinates from StatsBomb shot freeze-frame events.
    This is event-based snapshot data, not continuous optical tracking.
    """
    from statsbombpy import sb
    events = sb.events(match_id=int(match_id))
    if events is None or events.empty:
        return pd.DataFrame()

    rows = []
    shots = events[events["type"].astype(str).str.lower() == "shot"]
    for _, shot in shots.iterrows():
        freeze = shot.get("shot_freeze_frame")
        if not isinstance(freeze, list):
            continue
        shot_id = shot.get("id")
        timestamp = shot.get("timestamp")
        for item in freeze:
            if not isinstance(item, dict):
                continue
            loc = item.get("location")
            player = item.get("player") or {}
            if not isinstance(loc, (list, tuple)) or len(loc) < 2:
                continue
            if not isinstance(player, dict):
                player = {}
            rows.append({
                "shot_id": str(shot_id),
                "timestamp": timestamp,
                "player_name": player.get("name", "بازیکن ناشناس"),
                "team_name": "هم‌تیمی" if item.get("teammate") else "حریف",
                "x": float(loc[0]),
                "y": float(loc[1]),
                "is_goalkeeper": str((item.get("position") or {}).get("name","")).lower() == "goalkeeper",
                "shot_outcome": (shot.get("shot") or {}).get("outcome", {}).get("name", "")
                    if isinstance(shot.get("shot"), dict) else "",
                "shot_team": shot.get("team"),
                "shot_player": shot.get("player"),
            })
    return pd.DataFrame(rows)
