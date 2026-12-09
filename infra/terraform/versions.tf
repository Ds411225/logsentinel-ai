terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.51, < 7.0"
    }
    rhcs = {
      source  = "terraform-redhat/rhcs"
      version = "~> 1.7"
    }
  }

  # State remoto: crie o bucket e a tabela antes (veja README) e descomente.
  # backend "s3" {
  #   bucket         = "logsentinel-tfstate-<sua-conta>"
  #   key            = "rosa/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "logsentinel-tflock"
  #   encrypt        = true
  # }
}
