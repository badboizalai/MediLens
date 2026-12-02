terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.80" }
  }
  # Remote state template (placeholders; mirror envs/staging/README.md). Uncomment once the bucket/table exist.
  # backend "s3" {
  #   bucket         = "REPLACE-medilens-prod-tfstate"
  #   key            = "envs/prod/terraform.tfstate"
  #   region         = "ap-southeast-1"
  #   dynamodb_table = "REPLACE-medilens-prod-tflock"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = "ap-southeast-1"
  default_tags {
    tags = { project = "medilens", env = "prod", managed_by = "terraform" }
  }
}
