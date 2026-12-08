from uploader_youtube import get_authenticated_service

def main():
    print("🔒 Starting YouTube Authentication for VKVV PANDIT...")
    print("A browser window will open. Please select the VKVV PANDIT YouTube account.")
    service = get_authenticated_service()
    print("✅ YouTube Authentication Successful! token.pickle has been saved for VKVV PANDIT.")

if __name__ == "__main__":
    main()
