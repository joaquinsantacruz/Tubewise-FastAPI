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

    # 1️⃣ Obtener analíticas históricas
    youtube_analytics = build("youtubeAnalytics", "v2", credentials=creds)
    analytics = youtube_analytics.reports().query(
        ids="channel==MINE",
        startDate=start_date,
        endDate=end_date,
        metrics="views,estimatedMinutesWatched,subscribersGained,subscribersLost",
        dimensions="day",
        sort="day"
    ).execute()

    # 2️⃣ Obtener estadísticas totales del canal
    youtube_data = build("youtube", "v3", credentials=creds)
    channel_stats = youtube_data.channels().list(part="statistics", mine=True).execute()
    
    stats = channel_stats["items"][0]["statistics"]
    total_subscribers = int(stats["subscriberCount"])
    total_channel_views = int(stats["viewCount"])
    total_videos = int(stats["videoCount"])

    # 3️⃣ Calcular totales de periodo
    total_views_period = sum(int(row[1]) for row in analytics.get("rows", []))
    total_subs_period = sum(int(row[3]) - int(row[4]) for row in analytics.get("rows", []))

    return {
        "channel_name": wc.channel_name,
        "youtube_channel_id": wc.youtube_channel_id,
        "totals": {
            "subscribers_now": total_subscribers,
            "channel_views_total": total_channel_views,
            "videos_total": total_videos,
            "views_period": total_views_period,
            "subscribers_period": total_subs_period,
        },
        "daily": [
            {
                "date": r[0],
                "views": int(r[1]),
                "minutes_watched": int(r[2]),
                "subs_gained": int(r[3]),
                "subs_lost": int(r[4]),
                "net_subs": int(r[3]) - int(r[4])
            } for r in analytics.get("rows", [])
        ],
    }