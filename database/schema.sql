-- Bum Bunny · MySQL schema (MySQL 8.0+ / MariaDB 10.5+)
-- Kullanım:  python backend/manage.py init-db     (veritabanını da oluşturur)
-- Elle çalıştırmak için aşağıdaki iki satırı kullanabilirsiniz.

CREATE DATABASE IF NOT EXISTS bumbunny CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bumbunny;

-- ---------------------------------------------------------------- menu
CREATE TABLE IF NOT EXISTS categories (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  parent_id   INT UNSIGNED NULL,
  name        VARCHAR(60)  NOT NULL,
  slug        VARCHAR(60)  NOT NULL,
  sort_order  INT          NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uq_categories_slug (slug),
  CONSTRAINT fk_categories_parent FOREIGN KEY (parent_id) REFERENCES categories (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS products (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  category_id   INT UNSIGNED NOT NULL,
  name          VARCHAR(80)  NOT NULL,
  description   VARCHAR(500) NULL,
  origin        VARCHAR(40)  NULL,
  is_daily      TINYINT(1)   NOT NULL DEFAULT 0,
  is_available  TINYINT(1)   NOT NULL DEFAULT 1,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_products_category (category_id),
  CONSTRAINT fk_products_category FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS product_variants (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  product_id  INT UNSIGNED NOT NULL,
  label       VARCHAR(30)  NOT NULL,
  price       DECIMAL(6,2) NOT NULL,
  PRIMARY KEY (id),
  KEY idx_variants_product (product_id),
  CONSTRAINT chk_variant_price CHECK (price >= 0),
  CONSTRAINT fk_variants_product FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS product_images (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  product_id  INT UNSIGNED NOT NULL,
  url         VARCHAR(255) NOT NULL,
  is_cover    TINYINT(1)   NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  KEY idx_images_product (product_id),
  CONSTRAINT fk_images_product FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS tags (
  id    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  name  VARCHAR(40)  NOT NULL,
  type  ENUM('DIETARY','FLAVOR','TEMPERATURE') NOT NULL DEFAULT 'FLAVOR',
  PRIMARY KEY (id),
  UNIQUE KEY uq_tags_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS product_tags (
  product_id  INT UNSIGNED NOT NULL,
  tag_id      INT UNSIGNED NOT NULL,
  PRIMARY KEY (product_id, tag_id),
  CONSTRAINT fk_ptags_product FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE,
  CONSTRAINT fk_ptags_tag     FOREIGN KEY (tag_id)     REFERENCES tags (id)     ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------- campaigns
CREATE TABLE IF NOT EXISTS campaigns (
  id           INT UNSIGNED NOT NULL AUTO_INCREMENT,
  title        VARCHAR(80)  NOT NULL,
  description  VARCHAR(300) NULL,
  max_price    DECIMAL(6,2) NOT NULL,
  starts_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  is_active    TINYINT(1)   NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  CONSTRAINT chk_campaign_price CHECK (max_price >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS campaign_products (
  campaign_id  INT UNSIGNED NOT NULL,
  product_id   INT UNSIGNED NOT NULL,
  role         ENUM('DESSERT','DRINK') NOT NULL,
  PRIMARY KEY (campaign_id, product_id),
  CONSTRAINT fk_cp_campaign FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE,
  CONSTRAINT fk_cp_product  FOREIGN KEY (product_id)  REFERENCES products (id)  ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------- admin & events
CREATE TABLE IF NOT EXISTS admin_users (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  username    VARCHAR(40)  NOT NULL,
  pw_hash     VARCHAR(255) NOT NULL,          -- bcrypt
  role        ENUM('OWNER','STAFF') NOT NULL DEFAULT 'STAFF',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_admin_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS audit_logs (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  admin_id    INT UNSIGNED NULL,
  action      VARCHAR(40)  NOT NULL,
  entity      VARCHAR(30)  NOT NULL,
  entity_id   INT UNSIGNED NULL,
  details     VARCHAR(500) NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_audit_created (created_at),
  CONSTRAINT fk_audit_admin FOREIGN KEY (admin_id) REFERENCES admin_users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS event_requests (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  contact_name  VARCHAR(80)  NOT NULL,
  email         VARCHAR(100) NOT NULL,
  phone         VARCHAR(20)  NOT NULL,
  purpose       VARCHAR(120) NULL, -- NULL only for legacy requests
  party_size    INT UNSIGNED NOT NULL,
  event_date    DATETIME     NOT NULL,          -- kafe yerel saati
  message       VARCHAR(500) NULL,
  status        ENUM('PENDING','APPROVED','REJECTED') NOT NULL DEFAULT 'PENDING',
  handled_by    INT UNSIGNED NULL,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_events_status (status),
  CONSTRAINT chk_event_party CHECK (party_size BETWEEN 1 AND 200),
  CONSTRAINT fk_events_admin FOREIGN KEY (handled_by) REFERENCES admin_users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------- gallery & cache version
CREATE TABLE IF NOT EXISTS gallery_images (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  url         VARCHAR(255) NOT NULL,
  caption     VARCHAR(120) NULL,
  sort_order  INT          NOT NULL DEFAULT 0,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Menü önbelleği sürümü: her admin kaydında artar, tüm worker'lar önbelleği tutarlı geçersiz kılar.
CREATE TABLE IF NOT EXISTS site_meta (
  k  VARCHAR(30) NOT NULL,
  v  BIGINT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (k)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO site_meta (k, v) VALUES ('menu', 1);

CREATE TABLE IF NOT EXISTS site_settings (
  id TINYINT PRIMARY KEY,
  value_json TEXT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
