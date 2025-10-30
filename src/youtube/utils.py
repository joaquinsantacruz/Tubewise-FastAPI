import httpx
import os

from datetime import datetime, timedelta,timezone
from google.oauth2.credentials import Credentials

async def refresh_google_token(refresh_token: str):
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            
            data={
                "client_id": os.getenv("GOOGLE_CLIENT_ID"),
                "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
                },
        )
        
        if response.status_code != 200:
            
             raise Exception(f"Failed to refresh token: {response.text}")
         
        
    data = response.json()
        
    return {
        "access_token": data["access_token"],
        "expires_at": datetime.utcnow() + timedelta(seconds=data["expires_in"])
    } 
    
    
async def get_youtube_credentials(workspace_channel, session):
    if not workspace_channel.google_acces_token or not workspace_channel.google_refresh_token:
        raise Exception("No Google credentials found for this channel")
    
    # Obtener la hora actual en UTC correctamente
    now = datetime.now(timezone.utc)

    # Si no hay expiry o ya venció → refrescar el token
    if not workspace_channel.token_expiry or workspace_channel.token_expiry < now:
        refreshed = await refresh_google_token(workspace_channel.google_refresh_token)
        workspace_channel.google_acces_token = refreshed["access_token"]
        workspace_channel.token_expiry = refreshed["expires_at"]

        session.add(workspace_channel)
        session.commit()
        session.refresh(workspace_channel)

    # Crear credenciales válidas para Google API
    creds = Credentials(
        token=workspace_channel.google_acces_token,
        refresh_token=workspace_channel.google_refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        scopes=[
            "https://www.googleapis.com/auth/youtube.readonly",
            "https://www.googleapis.com/auth/yt-analytics.readonly",
        ],
    )
    return creds