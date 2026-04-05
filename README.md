# Finance Backend System

## Overview
Backend system with role-based access control and financial analytics.

## Features
- User roles (admin, analyst, viewer)
- Full transaction CRUD
- Filtering (type, category, date)
- Pagination
- Dashboard analytics + recent activity

## Design Highlights
- RBAC via decorators
- Aggregation queries for dashboard
- Simple, maintainable architecture

## Tech Stack
Flask, SQLite, SQLAlchemy

## Sample API Usage

### Create User
POST /users  
Header: role: admin  

{
  "name": "test",
  "email": "test@mail.com",
  "role": "admin"
}

### Get Dashboard
GET /dashboard  
Header: role: viewer
