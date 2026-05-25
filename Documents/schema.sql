CREATE TABLE Usuari (
  id INT PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  email VARCHAR(100) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL
);

CREATE TABLE Categoria (
  id INT PRIMARY KEY,
  nom VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE Soci (
  id INT PRIMARY KEY,
  nif VARCHAR(20) NOT NULL UNIQUE,
  nom VARCHAR(50) NOT NULL,
  cognoms VARCHAR(100),
  email VARCHAR(100) NOT NULL,
  telefon VARCHAR(20),
  adreca VARCHAR(255),
  codi_postal VARCHAR(10),
  ciutat VARCHAR(50),
  pais VARCHAR(50),
  tipus_pagament VARCHAR(20) NOT NULL,
  iban VARCHAR(50),
  data_alta DATE NOT NULL,
  data_baixa DATE
);

CREATE TABLE Noticia (
  id INT PRIMARY KEY,
  titol VARCHAR(200) NOT NULL,
  contingut CLOB NOT NULL,
  imatge_url VARCHAR(255),
  enllac_extern VARCHAR(255),
  data_publicacio DATE NOT NULL,
  origen VARCHAR(20) NOT NULL,
  instagram_id VARCHAR(100),
  usuari_id INT NOT NULL,
  FOREIGN KEY (usuari_id) REFERENCES Usuari(id)
);

CREATE TABLE Donacio (
  id INT PRIMARY KEY,
  import DECIMAL(10, 2) NOT NULL,
  data DATE NOT NULL,
  metode_pagament VARCHAR(20) NOT NULL,
  nom_donant VARCHAR(100),
  email_donant VARCHAR(100),
  soci_id INT,
  FOREIGN KEY (soci_id) REFERENCES Soci(id)
);

CREATE TABLE Noticia_Categoria (
  noticia_id INT NOT NULL,
  categoria_id INT NOT NULL,
  PRIMARY KEY (noticia_id, categoria_id),
  FOREIGN KEY (noticia_id) REFERENCES Noticia(id),
  FOREIGN KEY (categoria_id) REFERENCES Categoria(id)
);
