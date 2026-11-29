# Pinterest Downloader

Pinterest Downloader is a tool that allows users to download images from Pinterest links.

The project consists of two complementary programs:

- **Pinterest Downloader**: retrieves and downloads images available from a Pinterest link.
- **Pinterest Session Manager**: manages the Pinterest session used by the downloader.

## How It Works

### Pinterest Downloader

The downloader retrieves images associated with the Pinterest link provided by the user.

When launched, it asks for:

1. The Pinterest link to process.
2. The desired number of images.

The retrieved images are automatically saved in a new folder. Folders are numbered sequentially to keep each download organized and separate.

The program also avoids saving duplicate images and skips detected advertising content on the page.

The actual number of images downloaded may vary depending on the available content, Pinterest restrictions, and the session status.

### Pinterest Session Manager

The session manager allows users to create and manage the Pinterest session used by the downloader.

It provides the following features:

- **Connect to Pinterest** in a browser window.
- **Save the session** so the downloader can reuse it.
- **Check the session file status** without displaying sensitive cookie values.
- **Test the session** by opening Pinterest with it.
- **Renew the session** if it is no longer valid.
- **Delete the session** when the user no longer wishes to keep it.

The session manager does not ask for the password in the terminal. The login process takes place directly on the Pinterest website in the browser.

## Usage

### 1. Set Up Your Session

Open Pinterest Session Manager and select the login option.

A Pinterest browser window will open. Log in to your account, then return to the session manager and confirm that you want to save the session.

The session will then be stored locally in a file named `pinterest_session.json`.

### 2. Download Images

Open Pinterest Downloader.

Enter the Pinterest link you want to process, then specify the number of images to download. The program will start retrieving the images and save them in a dedicated folder.

If a valid session is available, the downloader will automatically load it.

### 3. Manage an Existing Session

You can open Pinterest Session Manager at any time to check the session file, test the connection, renew the session, or delete it.

If Pinterest asks you to log in again, simply use the session renewal feature and restart the download.

## How the Two Programs Work Together

Both programs use the same `pinterest_session.json` file.

For session sharing to work, both executables must be placed in the same folder as the session file.

The session is stored on the user's computer and is not intended to be shared.

## Security and Privacy

The `pinterest_session.json` file contains session information that may allow access to the user's Pinterest account.

**It must be treated as a confidential file.**

- Never share this file.
- Never publish it online or upload it to a public repository.
- Never send it to another person.
- Keep it in a private location.
- Delete it when you no longer want to keep the session on your computer.

The session manager only displays general information about the file and does not reveal cookie values.

## Important Information

- A Pinterest session may expire or become invalid. You may then need to log in again.
- The program's functionality depends on Pinterest and may be affected if Pinterest changes its interface or login mechanisms.
- Some content may be unavailable, private, or subject to restrictions.
- The number of images downloaded depends on the images accessible on the page.
- Use of this tool must comply with Pinterest's Terms of Service, as well as copyright laws and the rights of content creators.

---

**Pinterest Downloader** — Pinterest image downloading and local session management.
