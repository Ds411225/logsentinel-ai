variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "demo"
}

variable "owner" {
  type    = string
  default = "dionatan-mello"
}

variable "cluster_name" {
  type    = string
  default = "logsentinel"
}

variable "openshift_version" {
  description = "Versão do OpenShift suportada pelo ROSA HCP (consulte: rosa list versions --hosted-cp)"
  type        = string
  default     = "4.17.3"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "azs" {
  type    = list(string)
  default = ["us-east-1a", "us-east-1b", "us-east-1c"]
}

variable "compute_machine_type" {
  type    = string
  default = "m6a.xlarge"
}

variable "replicas" {
  description = "Nós de trabalho (ROSA HCP exige múltiplo do número de AZs privadas)"
  type        = number
  default     = 3
}
