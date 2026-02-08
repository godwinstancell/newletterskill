#!/usr/bin/env python3
"""
Publish newsletter to Google Docs using the Docs API.
Handles OAuth authentication and markdown-to-Docs conversion.
"""

import argparse
import os
import re
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

from dotenv import load_dotenv

# Google API imports
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Load environment variables
load_dotenv()

# OAuth scopes needed
SCOPES = [
    'https://www.googleapis.com/auth/documents',
    'https://www.googleapis.com/auth/drive.file'
]

TOKEN_PATH = Path('token.json')
CREDENTIALS_PATH = Path('credentials.json')


def get_credentials() -> Optional[Credentials]:
    """
    Get or refresh OAuth credentials.
    
    Returns:
        Valid credentials or None if auth fails
    """
    creds = None
    
    # Check for existing token
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    
    # Refresh or get new credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"Token refresh failed: {e}")
                creds = None
        
        if not creds:
            # Check for credentials file
            if not CREDENTIALS_PATH.exists():
                # Try to create from env vars
                client_id = os.getenv('GOOGLE_CLIENT_ID')
                client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
                
                if client_id and client_secret and client_id != 'your_client_id_here':
                    # Create credentials.json from env vars
                    import json
                    creds_data = {
                        "installed": {
                            "client_id": client_id,
                            "client_secret": client_secret,
                            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                            "token_uri": "https://oauth2.googleapis.com/token",
                            "redirect_uris": ["http://localhost"]
                        }
                    }
                    with open(CREDENTIALS_PATH, 'w') as f:
                        json.dump(creds_data, f)
                else:
                    print("Error: No credentials found.", file=sys.stderr)
                    print("Please either:", file=sys.stderr)
                    print("  1. Add credentials.json to workspace root, OR", file=sys.stderr)
                    print("  2. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env", file=sys.stderr)
                    return None
            
            # Run OAuth flow
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next run
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    
    return creds


def markdown_to_docs_requests(markdown: str) -> List[Dict[str, Any]]:
    """
    Convert markdown content to Google Docs API requests.
    
    Args:
        markdown: The markdown content
        
    Returns:
        List of Docs API request objects
    """
    requests = []
    lines = markdown.split('\n')
    current_index = 1  # Docs index starts at 1
    
    for line in lines:
        if not line.strip():
            # Empty line
            requests.append({
                'insertText': {
                    'location': {'index': current_index},
                    'text': '\n'
                }
            })
            current_index += 1
            continue
        
        # Determine formatting
        text = line
        style = None
        
        if line.startswith('# '):
            text = line[2:] + '\n'
            style = 'HEADING_1'
        elif line.startswith('## '):
            text = line[3:] + '\n'
            style = 'HEADING_2'
        elif line.startswith('### '):
            text = line[4:] + '\n'
            style = 'HEADING_3'
        elif line.startswith('* ') or line.startswith('- '):
            text = '• ' + line[2:] + '\n'
        elif line.startswith('---'):
            text = '─' * 50 + '\n'
        elif line.startswith('!['):
            # Image - skip for now (images need separate handling)
            match = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', line)
            if match:
                alt_text = match.group(1)
                text = f'[Image: {alt_text}]\n'
            else:
                text = line + '\n'
        else:
            text = line + '\n'
        
        # Insert text
        requests.append({
            'insertText': {
                'location': {'index': current_index},
                'text': text
            }
        })
        
        # Apply heading style if needed
        if style:
            requests.append({
                'updateParagraphStyle': {
                    'range': {
                        'startIndex': current_index,
                        'endIndex': current_index + len(text)
                    },
                    'paragraphStyle': {
                        'namedStyleType': style
                    },
                    'fields': 'namedStyleType'
                }
            })
        
        current_index += len(text)
    
    return requests


def upload_image_to_drive(service, image_path: Path) -> Optional[str]:
    """
    Upload an image to Google Drive and return its ID.
    
    Args:
        service: Google Drive API service
        image_path: Path to the image file
        
    Returns:
        Drive file ID or None if upload fails
    """
    try:
        file_metadata = {
            'name': image_path.name,
            'mimeType': 'image/png'
        }
        media = MediaFileUpload(
            str(image_path),
            mimetype='image/png',
            resumable=True
        )
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id'
        ).execute()
        
        # Make file publicly accessible for embedding
        service.permissions().create(
            fileId=file['id'],
            body={'type': 'anyone', 'role': 'reader'}
        ).execute()
        
        return file['id']
    except Exception as e:
        print(f"  Failed to upload image: {e}")
        return None


def publish_to_docs(
    newsletter_path: str,
    title: Optional[str] = None,
    doc_id: Optional[str] = None
) -> Optional[str]:
    """
    Publish newsletter to Google Docs with embedded images.
    
    Args:
        newsletter_path: Path to newsletter markdown
        title: Document title (defaults to first heading)
        doc_id: Existing doc ID to update (creates new if None)
        
    Returns:
        URL to the created/updated document
    """
    # Get credentials
    creds = get_credentials()
    if not creds:
        return None
    
    # Build services
    docs_service = build('docs', 'v1', credentials=creds)
    drive_service = build('drive', 'v3', credentials=creds)
    
    # Read newsletter
    newsletter_dir = Path(newsletter_path).parent
    with open(newsletter_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract title from first heading if not provided
    if not title:
        match = re.search(r'^# (.+)$', content, re.MULTILINE)
        title = match.group(1) if match else 'Newsletter'
    
    print(f"Publishing: {title}")
    
    # Find all images and upload them first
    image_pattern = re.compile(r'!\[([^\]]*)\]\(([^)]+)\)')
    images_to_embed = []  # [(alt_text, image_url)]
    
    for match in image_pattern.finditer(content):
        alt_text = match.group(1)
        image_path_str = match.group(2)
        
        # Resolve image path relative to newsletter
        if image_path_str.startswith('.'):
            image_path = newsletter_dir / image_path_str
        else:
            image_path = Path(image_path_str)
        
        if image_path.exists():
            print(f"  Uploading image: {image_path.name}")
            file_id = upload_image_to_drive(drive_service, image_path)
            if file_id:
                # Get public URL for the image
                image_url = f"https://drive.google.com/uc?id={file_id}"
                images_to_embed.append((alt_text, image_url, match.group(0)))
                print(f"    ✓ Uploaded: {file_id}")
            else:
                print(f"    ✗ Failed to upload")
        else:
            print(f"  Image not found: {image_path}")
    
    # Create or get document
    if doc_id:
        # Update existing document - clear content first
        doc = docs_service.documents().get(documentId=doc_id).execute()
        end_index = doc['body']['content'][-1]['endIndex']
        if end_index > 2:
            docs_service.documents().batchUpdate(
                documentId=doc_id,
                body={
                    'requests': [{
                        'deleteContentRange': {
                            'range': {'startIndex': 1, 'endIndex': end_index - 1}
                        }
                    }]
                }
            ).execute()
    else:
        # Create new document
        doc = docs_service.documents().create(body={'title': title}).execute()
        doc_id = doc['documentId']
        print(f"  Created new document: {doc_id}")
    
    # Remove image markdown from content (we'll add images after)
    content_without_images = content
    image_positions = []  # Track where images should go
    
    for alt_text, image_url, original_md in images_to_embed:
        # Replace image markdown with a placeholder we can find later
        placeholder = f"[[IMAGE_PLACEHOLDER:{alt_text}]]"
        content_without_images = content_without_images.replace(original_md, placeholder)
    
    # Convert markdown to Docs requests (text only)
    requests = markdown_to_docs_requests(content_without_images)
    
    # Apply text content first
    if requests:
        docs_service.documents().batchUpdate(
            documentId=doc_id,
            body={'requests': requests}
        ).execute()
    
    # Now find placeholders and insert images
    if images_to_embed:
        # Get updated document to find placeholder positions
        doc = docs_service.documents().get(documentId=doc_id).execute()
        doc_content = doc.get('body', {}).get('content', [])
        
        # Find all text in document and locate placeholders
        image_requests = []
        for alt_text, image_url, _ in reversed(images_to_embed):
            placeholder = f"[[IMAGE_PLACEHOLDER:{alt_text}]]"
            
            # Search for placeholder in document content
            for element in doc_content:
                if 'paragraph' in element:
                    for para_element in element['paragraph'].get('elements', []):
                        if 'textRun' in para_element:
                            text = para_element['textRun'].get('content', '')
                            if placeholder in text:
                                start_idx = para_element.get('startIndex', 0)
                                end_idx = para_element.get('endIndex', 0)
                                
                                # Delete placeholder and insert image
                                image_requests.append({
                                    'deleteContentRange': {
                                        'range': {
                                            'startIndex': start_idx,
                                            'endIndex': end_idx
                                        }
                                    }
                                })
                                image_requests.append({
                                    'insertInlineImage': {
                                        'location': {'index': start_idx},
                                        'uri': image_url,
                                        'objectSize': {
                                            'width': {'magnitude': 400, 'unit': 'PT'},
                                            'height': {'magnitude': 225, 'unit': 'PT'}
                                        }
                                    }
                                })
                                break
        
        if image_requests:
            try:
                docs_service.documents().batchUpdate(
                    documentId=doc_id,
                    body={'requests': image_requests}
                ).execute()
                print(f"  ✓ Embedded {len(images_to_embed)} images")
            except Exception as e:
                print(f"  Warning: Could not embed images: {e}")
    
    doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
    print(f"\n✓ Published to Google Docs!")
    print(f"  URL: {doc_url}")
    
    return doc_url


def main():
    parser = argparse.ArgumentParser(
        description="Publish newsletter to Google Docs"
    )
    parser.add_argument(
        "newsletter",
        nargs='?',
        default=".tmp/newsletter.md",
        help="Path to newsletter markdown (default: .tmp/newsletter.md)"
    )
    parser.add_argument(
        "--title", "-t",
        help="Document title (defaults to first heading)"
    )
    parser.add_argument(
        "--doc-id", "-d",
        help="Existing document ID to update (creates new if not specified)"
    )
    
    args = parser.parse_args()
    
    if not Path(args.newsletter).exists():
        print(f"Error: Newsletter not found: {args.newsletter}", file=sys.stderr)
        sys.exit(1)
    
    url = publish_to_docs(args.newsletter, args.title, args.doc_id)
    
    if url:
        print(f"\nOpen in browser: {url}")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
