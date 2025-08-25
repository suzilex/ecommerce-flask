-- Insert Admin User (password: admin123)
INSERT INTO users (name, email, password, role)
VALUES ('Admin User', 'admin@example.com',
        '$2b$12$wR9ce0Za9e8cnEblhM/qU.7DgPFrQw5sGwe3M1LhO2ySwh7fhT0T2', 'admin');

-- Insert Normal User (password: user123)
INSERT INTO users (name, email, password, role)
VALUES ('Test User', 'user@example.com',
        '$2b$12$XzM7j59B4Ge5MfScbhuJqOcGhC6M1D2h93EeFuh0C/Ak4Kq0GqFJe', 'user');

-- Insert Sample Products
INSERT INTO products (name, description, price, stock, image)
VALUES 
('Laptop', 'High performance laptop', 999.99, 10, NULL),
('Smartphone', 'Latest Android smartphone', 699.50, 15, NULL),
('Headphones', 'Noise-cancelling headphones', 199.99, 25, NULL),
('Smartwatch', 'Waterproof smartwatch', 149.00, 20, NULL),
('Camera', 'Professional DSLR camera', 1200.00, 5, NULL);
