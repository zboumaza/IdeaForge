# Getting Started with Create React App

This project was bootstrapped with [Create React App](https://github.com/facebook/create-react-app).

## Available Scripts

In the project directory, you can run:

### `npm start`

Runs the app in the development mode.\
Open [http://localhost:3000](http://localhost:3000) to view it in the browser.

The page will reload if you make edits.\
You will also see any lint errors in the console.

### `npm test`

Launches the test runner in the interactive watch mode.\
See the section about [running tests](https://facebook.github.io/create-react-app/docs/running-tests) for more information.

### `npm run build`

Builds the app for production to the `build` folder.\
It correctly bundles React in production mode and optimizes the build for the best performance.

The build is minified and the filenames include the hashes.\
Your app is ready to be deployed!

See the section about [deployment](https://facebook.github.io/create-react-app/docs/deployment) for more information.

### `npm run eject`

**Note: this is a one-way operation. Once you `eject`, you can’t go back!**

If you aren’t satisfied with the build tool and configuration choices, you can `eject` at any time. This command will remove the single build dependency from your project.

Instead, it will copy all the configuration files and the transitive dependencies (webpack, Babel, ESLint, etc) right into your project so you have full control over them. All of the commands except `eject` will still work, but they will point to the copied scripts so you can tweak them. At this point you’re on your own.

You don’t have to ever use `eject`. The curated feature set is suitable for small and middle deployments, and you shouldn’t feel obligated to use this feature. However we understand that this tool wouldn’t be useful if you couldn’t customize it when you are ready for it.

# IdeaForge

A collaborative idea management platform — submit ideas, form teams, create plans and tasks.

## Stack
- **Backend**: Python 3.12, Django, DRF, PostgreSQL 16, Redis, Celery  
- **Frontend**: React + TypeScript  

---

## Prerequisites
- Python 3.12
- Node.js 18+
- PostgreSQL 16
- Redis

---

## Setup

### 1. Database
```bash
psql -U postgres
CREATE DATABASE ideaforge_db;
CREATE USER ideaforge_user WITH PASSWORD 'ideaforge_pass';
GRANT ALL PRIVILEGES ON DATABASE ideaforge_db TO ideaforge_user;
\q
```

### 2. Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser  # optional, for admin panel
python manage.py runserver
```

### 3. Redis + Celery (for notifications)
```bash
redis-server
celery -A backend worker -l info
```

### 4. Frontend
```bash
cd frontend
npm install
npm run dev
```

### 5. Access
- Frontend: http://localhost:5173  
- Backend API: http://localhost:8000  
- Admin: http://localhost:8000/admin
