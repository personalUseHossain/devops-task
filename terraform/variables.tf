variable "region" {
  type    = string
  default = "ap-southeast-1"
}

variable "environment" {
  type = string
  validation {
    condition     = contains(["staging", "production"], var.environment)
    error_message = "Use staging or production."
  }
}

variable "instance_type" {
  type    = string
  default = "t3.micro"
}

variable "image_tag" {
  type    = string
  default = "0.1.0"
}