from fastapi import Depends, HTTPException
from sqlmodel import Session, select
from src.db import get_session
from src.users.models import User
import secrets
import os


def get_user_by_username(
    username: str,
    session: Session
):
    user = session.exec(select(User).where(User.email == username)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def get_user_by_email(
    email: str,
    session: Session
):
    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def get_user_by_email_or_create(
    email: str,
    session: Session,
    name: str = None,
    profile_picture: str = None
):
    from src.auth.utils import hash_password
    
    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        user = User(
            email=email,
            name=name,
            profile_picture=profile_picture,
            hashed_password=hash_password(secrets.token_urlsafe(16))
        )
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def extract_s3_key_from_url(url: str, bucket_name: str, cloudfront_domain: str = None) -> str:
    """
    Extract the S3 key from a URL (S3 or CloudFront).
    
    Args:
        url: The URL to extract the key from
        bucket_name: The S3 bucket name
        cloudfront_domain: The CloudFront domain (optional)
        
    Returns:
        str: The S3 key
    """
    if "s3.amazonaws.com" in url:
        # S3 URL format: https://bucket.s3.amazonaws.com/key
        return url.split(f"{bucket_name}.s3.amazonaws.com/")[-1]
    elif cloudfront_domain and cloudfront_domain in url:
        # CloudFront URL format: https://domain/key
        return url.split(f"{cloudfront_domain}/")[-1]
    else:
        # Assume it's already a key or different format
        return url


def convert_s3_to_cloudfront_url(s3_key: str, cloudfront_domain: str) -> str:
    """
    Convert an S3 key to a CloudFront URL.
    
    Args:
        s3_key: The S3 object key
        cloudfront_domain: The CloudFront domain
        
    Returns:
        str: The CloudFront URL
    """
    return f"https://{cloudfront_domain}/{s3_key}"


def get_profile_picture_bucket_config():
    """
    Get the profile picture bucket configuration from environment variables.
    
    Returns:
        tuple: (bucket_name, cloudfront_domain)
    """
    bucket_name = os.getenv("PROFILE_PICTURE_BUCKET", "tubewise-profile-pictures")
    cloudfront_domain = os.getenv("PROFILE_PICTURE_CLOUDFRONT_DOMAIN")
    return bucket_name, cloudfront_domain