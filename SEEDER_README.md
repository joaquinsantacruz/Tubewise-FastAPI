# Database Seeder

This seeder populates the database tables with default values that are necessary for the application to function.

## Tables that are populated:

### 1. project_statuses
- ID: 1, name: "pending"
- ID: 2, name: "in_progress" 
- ID: 3, name: "completed"

### 2. priorities
- ID: 1, name: "low"
- ID: 2, name: "medium"
- ID: 3, name: "high"

### 3. roles
- ID: 1, name: "channel_manager"
- ID: 2, name: "collaborator"

### 4. idea_states
- ID: 1, name: "scrapped"
- ID: 2, name: "idea"
- ID: 3, name: "project"

### 5. task_statuses
- ID: 1, name: "not_started"
- ID: 2, name: "in_progress"
- ID: 3, name: "submitted"
- ID: 4, name: "approved"
- ID: 5, name: "modification_requested"
- ID: 6, name: "completed"

## Ways to run the seeder:

### Option 1: Command from terminal
```bash
# From the project root directory
python run_seeders.py
```

### Option 2: Python Module
```bash
# From the project root directory
python -m src.seeders
```

### Option 3: Programmatically
```python
from src.seeders import run_seeders

# Run all seeders
run_seeders()
```

## How to check if seeders worked successfully

### Option 1: Check seeder logs
The seeder outputs detailed logs showing what was inserted:
```bash
python run_seeders.py
# Look for output like: "Inserted project_status: pending"
```

### Option 2: Database verification script
Use the database checker to verify all seeded data:
```bash
# From the project root directory
python check_db.py
```

This script will validate that all required seed data exists in the database and report any missing entries.

## Seeder characteristics:

- **Idempotent**: Checks if data already exists before inserting it
- **Transactional**: If there's an error, it rolls back all changes
- **Specific IDs**: Assigns specific IDs to guarantee consistency
- **Logging**: Shows detailed information about the process

## Important notes:

1. The seeder should be run after Alembic migrations
2. It's safe to run it multiple times
3. If tables already have data, insertion will be skipped
4. IDs are hardcoded to maintain consistency in foreign key references

## Development integration:

For new projects, it's recommended to run the seeder after:
1. `alembic upgrade head`
2. `python run_seeders.py`

This ensures that all reference tables have the necessary values for the application to function.

