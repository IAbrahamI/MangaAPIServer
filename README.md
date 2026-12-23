MangaAPI Server setup

Setting Up a Python Virtual Environment and Installing Dependencies
Introduction

This README provides instructions on how to create a virtual environment using Python 3 and install required dependencies from a requirements.txt file.
Prerequisites

Ensure the following are installed on your system:

    Python 3: Download from Python's official website if not installed.
    pip: Typically included with Python 3 installations.

Steps to Set Up a Virtual Environment and Install Dependencies
1. Navigate to Your Project Directory

Open a terminal or command prompt and navigate to the directory where your project is located:

cd /path/to/your/project

2. Create a Virtual Environment

Run the following command to create a virtual environment:

python3 -m venv venv

Here:

    venv is the name of the virtual environment folder. You can replace it with any name you prefer.

3. Activate the Virtual Environment

    On Linux/MacOS:

source venv/bin/activate

On Windows:

    .\venv\Scripts\activate

Once activated, you should see the environment name (e.g., (venv)) in your terminal prompt.
4. Install Dependencies

With the virtual environment active, run the following command to install the required dependencies from the requirements.txt file:

pip install -r requirements.txt

5. Deactivate the Virtual Environment (Optional)

When you're done working in the virtual environment, deactivate it using:

deactivate

Additional Notes

    Upgrading pip: It’s a good idea to ensure pip is up to date before installing dependencies:

pip install --upgrade pip

Checking Installed Packages: To verify the installed packages in the environment:

pip list

Re-activating the Virtual Environment: If you close the terminal or deactivate the environment, simply re-activate it as shown in step 3.

API token

All /mangas routes need a bearer token: "Authorization: Bearer <token>". Only / and /health are open. Requests without the right token get 401.

The server reads the token from a file: the path in MANGA_API_TOKEN_FILE, by default /run/secrets/manga_api_token. It refuses to start if that file is missing or empty. There is no default token.

With Docker Compose the file is a secret kept outside the repo at /opt/secrets/manga_api_token. The container runs as uid 1503, so that user has to be able to read it:

    sudo mkdir -p /opt/secrets
    openssl rand -hex 32 | sudo tee /opt/secrets/manga_api_token > /dev/null
    sudo chown 1503:1503 /opt/secrets/manga_api_token
    sudo chmod 400 /opt/secrets/manga_api_token
    docker compose up -d --build

To see the token (e.g. to paste it into the app once): sudo cat /opt/secrets/manga_api_token
To change it, write a new value to the file and run: docker compose restart app

Running locally without Docker:

    MANGA_API_TOKEN_FILE=/path/to/token uvicorn app.main:app
