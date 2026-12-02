module "network" {
  source = "../../modules/network"

  name     = "medilens-prod"
  region   = "ap-southeast-1"
  vpc_cidr = "10.30.0.0/16"
  az_count = 3
  nat_mode = "per_az" # one NAT per AZ: no single point of failure

  # VERIFY bedrock-runtime endpoint availability in ap-southeast-1 (ADR-012).
  enable_bedrock_endpoint = true

  flow_log_retention_days = 365

  tags = local.tags
}
