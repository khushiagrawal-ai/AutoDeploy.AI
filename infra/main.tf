terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

variable "aws_region" {
  default = "ap-south-1" # Mumbai (lowest latency from Pune; switch to us-east-1 if preferred)
}

variable "instance_type" {
  default = "t3.micro" # AWS Free Tier eligible
}

variable "key_name" {
  description = "Name of your existing AWS EC2 SSH Key Pair"
  type        = string
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

resource "aws_security_group" "autodeploy_sg" {
  name        = "autodeploy-ai-v2-sg"
  description = "Allow SSH, HTTP (Nginx Canary), and Prometheus read access"

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Nginx Reverse Proxy (Canary Gateway)"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Prometheus API (for Vercel Control Plane telemetry)"
    from_port   = 9090
    to_port     = 9090
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "ml_host" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = var.key_name
  vpc_security_group_ids = [aws_security_group.autodeploy_sg.id]

  root_block_device {
    volume_size = 20 # Within 30GB AWS Free Tier EBS limit
    volume_type = "gp3"
  }

  user_data = <<-EOF
              #!/bin/bash
              set -e
              apt-get update -y
              apt-get install -y docker.io docker-compose-v2 curl jq
              systemctl enable --now docker
              usermod -aG docker ubuntu
              mkdir -p /opt/autodeploy
              chown -R ubuntu:ubuntu /opt/autodeploy
              EOF

  tags = {
    Name    = "AutoDeploy-AI-v2-Prod"
    Project = "AutoDeploy.AI"
  }
}

output "ec2_public_ip" {
  value = aws_instance.ml_host.public_ip
}

output "canary_gateway_url" {
  value = "http://${aws_instance.ml_host.public_ip}"
}

output "prometheus_url" {
  value = "http://${aws_instance.ml_host.public_ip}:9090"
}
