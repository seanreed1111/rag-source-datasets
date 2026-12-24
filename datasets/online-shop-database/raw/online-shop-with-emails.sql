BEGIN TRANSACTION;
CREATE TABLE customers (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, country TEXT NOT NULL, signup_year INTEGER NOT NULL, email TEXT);
INSERT INTO "customers" VALUES(1,'Ada Lovelace','UK',2021,'ada.lovelace@example.com');
INSERT INTO "customers" VALUES(2,'Grace Hopper','USA',2020,'grace.hopper@example.com');
INSERT INTO "customers" VALUES(3,'Alan Turing','UK',2022,'alan.turing@example.com');
INSERT INTO "customers" VALUES(4,'Katherine Johnson','USA',2022,'katherine.johnson@example.com');
INSERT INTO "customers" VALUES(5,'Linus Torvalds','Finland',2023,'linus.torvalds@example.com');
INSERT INTO "customers" VALUES(6,'Margaret Hamilton','USA',2023,'margaret.hamilton@example.com');
CREATE TABLE order_items (
  id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
  product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL);
INSERT INTO "order_items" VALUES(1,1,1,1);
INSERT INTO "order_items" VALUES(2,1,2,2);
INSERT INTO "order_items" VALUES(3,2,3,1);
INSERT INTO "order_items" VALUES(4,3,1,1);
INSERT INTO "order_items" VALUES(5,3,4,2);
INSERT INTO "order_items" VALUES(6,4,3,1);
INSERT INTO "order_items" VALUES(7,5,6,3);
INSERT INTO "order_items" VALUES(8,6,5,4);
INSERT INTO "order_items" VALUES(9,7,3,2);
INSERT INTO "order_items" VALUES(10,8,2,1);
INSERT INTO "order_items" VALUES(11,8,5,1);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
  order_year INTEGER NOT NULL, status TEXT NOT NULL);
INSERT INTO "orders" VALUES(1,1,2023,'shipped');
INSERT INTO "orders" VALUES(2,2,2023,'shipped');
INSERT INTO "orders" VALUES(3,2,2024,'shipped');
INSERT INTO "orders" VALUES(4,3,2024,'cancelled');
INSERT INTO "orders" VALUES(5,4,2024,'shipped');
INSERT INTO "orders" VALUES(6,5,2024,'pending');
INSERT INTO "orders" VALUES(7,1,2024,'shipped');
INSERT INTO "orders" VALUES(8,6,2024,'shipped');
CREATE TABLE products (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, price REAL NOT NULL);
INSERT INTO "products" VALUES(1,'Mechanical Keyboard','peripherals',120.0);
INSERT INTO "products" VALUES(2,'Wireless Mouse','peripherals',45.0);
INSERT INTO "products" VALUES(3,'4K Monitor','displays',420.0);
INSERT INTO "products" VALUES(4,'Laptop Stand','accessories',60.0);
INSERT INTO "products" VALUES(5,'USB-C Hub','accessories',35.0);
INSERT INTO "products" VALUES(6,'Webcam','peripherals',80.0);
COMMIT;
