provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "logsentinel-ai"
      Environment = var.environment
      ManagedBy   = "terraform"
      Owner       = var.owner
    }
  }
}

# Token offline do OpenShift Cluster Manager: export RHCS_TOKEN=...
provider "rhcs" {}
