from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlmodel import Session, select
from typing import List
from src.db import get_session
from src.users.models import User, UserPublic, UserUpdate
from src.users.utils import extract_s3_key_from_url, convert_s3_to_cloudfront_url, get_profile_picture_bucket_config
from src.auth.utils import get_current_user
from src.logging_config import get_logger
from dotenv import load_dotenv
import uuid
from common.s3_utils import upload_file_to_s3, delete_file_from_s3

# Get logger for this module
logger = get_logger(__name__)

load_dotenv()

router = APIRouter()

@router.get("/me", response_model=UserPublic, status_code=status.HTTP_200_OK)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
):
    if not current_user:
        raise HTTPException(status_code=404, detail="User not found")
    return current_user


@router.patch("/me", response_model=UserPublic, status_code=status.HTTP_200_OK)
def update_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not current_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user_data = user_update.model_dump(exclude_unset=True)
    current_user.sqlmodel_update(user_data)
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return current_user


@router.delete("/{user_id}", response_model=None, status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Delete user - Users can only delete themselves"""
    # Check if the user is trying to delete themselves
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own account"
        )
    
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    session.delete(user)
    session.commit()
    return None


@router.get("/{user_id}", response_model=UserPublic, status_code=status.HTTP_200_OK)
def get_user(
    user_id: int,
    session: Session = Depends(get_session)
):
    """Get user by ID - For testing purposes"""
    user = session.exec(select(User).where(User.id == user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/name/{user_name}", response_model=List[UserPublic], status_code=status.HTTP_200_OK)
def get_users_by_name(
    user_name: str,
    session: Session = Depends(get_session)
):
    users = session.exec(
        select(User).where(User.name.ilike(f"%{user_name}%"))
    ).all()

    if not users:
        raise HTTPException(status_code=404, detail="No users found with that name")
    
    return users


@router.get("/", response_model=List[UserPublic], status_code=status.HTTP_200_OK)
def list_users(
    skip: int = 0, 
    limit: int = 100, 
    session: Session = Depends(get_session),
):
    """List all users - For testing purposes"""
    users = session.exec(select(User).offset(skip).limit(limit)).all()
    return users


@router.post("/me/profile-picture", response_model=UserPublic, status_code=status.HTTP_200_OK)
async def upload_profile_picture(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Upload a profile picture for the current user.

    @route POST /me/profile-picture
    @param {UploadFile} file - The image file to upload
    @param {User} current_user - Authenticated user
    @param {Session} session - Database session
    @returns {UserPublic} - Updated user data with new profile picture URL
    @throws {400} - If file is not an image or too large
    @throws {404} - If user not found
    @throws {500} - If upload fails
    """
    if not current_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Validate file type
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only image files (JPEG, PNG, GIF, WebP) are allowed"
        )
    
    # Validate file size (5MB limit)
    max_size = 5 * 1024 * 1024  # 5MB
    file_content = await file.read()
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size must be less than 5MB"
        )
    
    try:
        # Get bucket configuration
        bucket_name, cloudfront_domain = get_profile_picture_bucket_config()
        
        # Generate unique filename
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
        unique_filename = f"profile-pictures/{current_user.id}/{uuid.uuid4()}.{file_extension}"
        
        # Upload to S3
        s3_url = upload_file_to_s3(
            file_content=file_content,
            bucket=bucket_name,
            key=unique_filename,
            content_type=file.content_type
        )
        
        # Convert S3 URL to CloudFront URL
        if cloudfront_domain:
            cloudfront_url = convert_s3_to_cloudfront_url(unique_filename, cloudfront_domain)
        else:
            # Fallback to S3 URL if CloudFront domain is not configured
            cloudfront_url = s3_url
        
        # Delete old profile picture if it exists
        if current_user.profile_picture:
            try:
                old_key = extract_s3_key_from_url(
                    current_user.profile_picture, 
                    bucket_name, 
                    cloudfront_domain
                )
                delete_file_from_s3(bucket_name, old_key)
            except Exception as e:
                # Log error but don't fail the upload
                logger.error(f"Failed to delete old profile picture: {e}")
        
        # Update user profile picture
        current_user.profile_picture = cloudfront_url
        session.add(current_user)
        session.commit()
        session.refresh(current_user)
        
        return current_user
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload profile picture: {str(e)}"
        )


@router.delete("/me/profile-picture", response_model=UserPublic, status_code=status.HTTP_200_OK)
async def delete_profile_picture(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Delete the current user's profile picture.

    @route DELETE /me/profile-picture
    @param {User} current_user - Authenticated user
    @param {Session} session - Database session
    @returns {UserPublic} - Updated user data with profile picture set to None
    @throws {404} - If user not found
    """
    if not current_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if current_user.profile_picture:
        try:
            # Get bucket configuration
            bucket_name, cloudfront_domain = get_profile_picture_bucket_config()
            
            # Extract key from URL and delete from S3
            old_key = extract_s3_key_from_url(
                current_user.profile_picture, 
                bucket_name, 
                cloudfront_domain
            )
            delete_file_from_s3(bucket_name, old_key)
        except Exception as e:
            # Log error but don't fail the deletion
            logger.error(f"Failed to delete profile picture from S3: {e}")
    
    # Update user profile picture to None
    current_user.profile_picture = None
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    
    return current_user