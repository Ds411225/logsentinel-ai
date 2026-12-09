output "cluster_id" {
  value = module.rosa_hcp.cluster_id
}

output "api_url" {
  value = module.rosa_hcp.cluster_api_url
}

output "console_url" {
  value = module.rosa_hcp.cluster_console_url
}

output "snapshots_bucket" {
  value = aws_s3_bucket.snapshots.bucket
}
