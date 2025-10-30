from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select
from googleapiclient.discovery import build
from src.db import get_session
from src.auth.utils import get_current_user
from src.workspaceChannels.models import WorkspaceChannel
from src.youtube.utils import refresh_google_token, get_youtube_credentials 

router = APIRouter()

@router.get("/analytics")
async def get_youtube_analytics(
    channel_id: int = Query(...),
    start_date: str = Query(...),
    end_date: str = Query(...),
    session: Session = Depends(get_session),
    current_user = Depends(get_current_user),
):
    wc = session.get(WorkspaceChannel, channel_id)
    if not wc:
        raise HTTPException(status_code=404, detail="Channel not found")

    if not wc.google_acces_token or not wc.google_refresh_token:
        raise HTTPException(status_code=400, detail="Channel not authorized")

    creds = await get_youtube_credentials(wc, session)
    youtube_analytics = build("youtubeAnalytics", "v2", credentials=creds)

    analytics = youtube_analytics.reports().query(
        ids="channel==MINE",
        startDate=start_date,
        endDate=end_date,
        metrics="views,estimatedMinutesWatched,subscribersGained,subscribersLost",
        dimensions="day",
        sort="day"
    ).execute()

    rows = analytics.get("rows", [])[-28:] if analytics.get("rows") else []

    # Totales del período (28 días)
    total_views_period = sum(int(r[1]) for r in rows)
    total_watch_time_period = sum(int(r[2]) for r in rows)
    total_subs_period = sum(int(r[3]) - int(r[4]) for r in rows)

    # Comparaciones entre el primer y último día
    first_views = int(rows[0][1]) if rows else 0
    last_views = int(rows[-1][1]) if rows else 0
    first_subs = int(rows[0][3]) - int(rows[0][4]) if rows else 0
    last_subs = int(rows[-1][3]) - int(rows[-1][4]) if rows else 0

    return {
        "channel_name": wc.channel_name,
        "youtube_channel_id": wc.youtube_channel_id,
        "totals": {
            "views": total_views_period,
            "watch_time": total_watch_time_period // 60,  # minutos → horas
            "subscribers": total_subs_period,
            "views_change": round(((last_views - first_views) / first_views * 100), 2) if first_views else 0,
            "subs_change": round(((last_subs - first_subs) / first_subs * 100), 2) if first_subs else 0,
        },
        "daily": [
            {
                "date": r[0],
                "views": int(r[1]),
                "watch_time": int(r[2]) // 60,
                "subscribers": int(r[3]) - int(r[4]),
            }
            for r in rows
        ],
    }
