# Cluster ROSA com Hosted Control Plane (HCP), roles e OIDC criados pelo módulo oficial
module "rosa_hcp" {
  source  = "terraform-redhat/rosa-hcp/rhcs"
  version = "~> 1.6"

  cluster_name           = var.cluster_name
  openshift_version      = var.openshift_version
  machine_cidr           = var.vpc_cidr
  aws_subnet_ids         = concat(module.vpc.private_subnets, module.vpc.public_subnets)
  aws_availability_zones = var.azs
  replicas               = var.replicas
  compute_machine_type   = var.compute_machine_type

  create_account_roles  = true
  account_role_prefix   = "${var.cluster_name}-account"
  create_oidc           = true
  create_operator_roles = true
  operator_role_prefix  = "${var.cluster_name}-operator"

  create_admin_user = true
}

# Bucket para snapshots do Elasticsearch e backups
resource "aws_s3_bucket" "snapshots" {
  bucket_prefix = "${var.cluster_name}-es-snapshots-"
  force_destroy = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "snapshots" {
  bucket = aws_s3_bucket.snapshots.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "snapshots" {
  bucket                  = aws_s3_bucket.snapshots.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
