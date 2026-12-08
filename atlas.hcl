# Atlas configuration for GeneralDoctor AI (Sulaiman DawaKhana) — PostgreSQL
# Docs: docs/DATABASE_ATLAS_NEON.md

variable "database_url" {
  type    = string
  default = getenv("DATABASE_URL")
}

variable "atlas_dev_url" {
  type    = string
  default = getenv("ATLAS_DEV_URL") != "" ? getenv("ATLAS_DEV_URL") : "docker://postgres/16/dev?search_path=public"
}

# Local Postgres / Docker dev database
env "local" {
  src = "file://database/schema"
  url = var.database_url != "" ? var.database_url : "postgres://postgres:postgres@localhost:5432/generaldoctor?sslmode=disable"
  dev = var.atlas_dev_url
  migration {
    dir = "file://database/migrations"
  }
  format {
    migrate {
      diff = "{{ sql . \"  \" }}"
    }
  }
}

# Neon shared development branch (use DIRECT non-pooled Neon URL)
env "neon_dev" {
  src = "file://database/schema"
  url = var.database_url
  dev = var.atlas_dev_url
  migration {
    dir = "file://database/migrations"
  }
}

# Neon ephemeral PR/feature branch (use DIRECT non-pooled Neon branch URL)
env "neon_branch" {
  src = "file://database/schema"
  url = var.database_url
  dev = var.atlas_dev_url
  migration {
    dir = "file://database/migrations"
  }
}

# Neon production branch (apply versioned migrations only; never use schema apply)
env "neon_prod" {
  url = var.database_url
  migration {
    dir = "file://database/migrations"
  }
  lint {
    destructive {
      error = true
    }
  }
}
