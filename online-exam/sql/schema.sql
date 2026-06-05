CREATE DATABASE online_exam;
USE online_exam;

CREATE TABLE users(
id INT AUTO_INCREMENT PRIMARY KEY,
name VARCHAR(100),
email VARCHAR(100),
mobile VARCHAR(20),
password VARCHAR(100),
course VARCHAR(50),
photo LONGTEXT,
status VARCHAR(20) DEFAULT 'pending'
);