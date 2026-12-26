-- Схема базы. Файл для чтения и для README: таблицы создаёт сам сервер (app/models.py).

CREATE TABLE users (
    id INTEGER NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    password_hash VARCHAR(200) NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (email)
);

CREATE TABLE images (
    name VARCHAR(40) NOT NULL, 
    data BLOB NOT NULL, 
    PRIMARY KEY (name)
);

CREATE TABLE recipes (
    id INTEGER NOT NULL, 
    user_id INTEGER NOT NULL, 
    title VARCHAR(120) NOT NULL, 
    subtitle VARCHAR(120), 
    category VARCHAR(40), 
    status VARCHAR(40) NOT NULL, 
    date DATE, 
    amount INTEGER, 
    description TEXT, 
    image_url VARCHAR(500), 
    planned_at DATETIME, 
    updated_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE tips (
    id INTEGER NOT NULL, 
    recipe_id INTEGER NOT NULL, 
    user_id INTEGER NOT NULL, 
    text VARCHAR(500) NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(recipe_id) REFERENCES recipes (id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_recipes_user_category ON recipes (user_id, category);

CREATE INDEX ix_recipes_user_date ON recipes (user_id, date);

CREATE INDEX ix_recipes_user_new ON recipes (user_id, id);

CREATE INDEX ix_tips_recipe ON tips (recipe_id, id);

CREATE INDEX ix_tips_user ON tips (user_id);

