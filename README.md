# Tubewise Backend

Repository containing the Backend of Tubewise, built with FastAPI and deployed on EC2.

## Features

- User Authentication (Email/Password)
- Google OAuth Integration
- User Management
- RESTful API Design
- Database Integration with SQLModel and PostgreSQL
- CI/CD with GitHub Actions

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL
- Google API Credentials (for OAuth)

### Installation

1. Clone the repository
```bash
git clone https://github.com/yourusername/Tubewise-fastapi.git
cd Tubewise-fastapi/tubewise-backend/services/main-backend
```

2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies
```bash
pip install -r requirements.txt
```

4. Set up environment variables
   - Create a `.env` file based on `.env.example`
   - Add your database URL and other configuration

### Setting up Google OAuth

1. Create a project in the [Google Developer Console](https://console.developers.google.com/)
2. Enable the Google+ API
3. Create OAuth credentials (Web application type)
4. Add your authorized JavaScript origins and redirect URIs
5. Copy your Client ID and Client Secret to the `.env` file

### Running the Application

```bash
uvicorn src.main:app --reload
```

Visit `http://localhost:8000/docs` to see the API documentation.

## Development

### Running Tests

```bash
pytest
```

### CI/CD

This project uses GitHub Actions for continuous integration and deployment. On push to the main branch:
1. Tests are run
2. If tests pass, the application is deployed to EC2

## API Documentation

API documentation is available at `/docs` when the server is running.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
