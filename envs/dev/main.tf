module "networking" {
  source        = "../../../tf-mod-networking/versions/v2"
  environment   = "dev"
  address_space = "10.10.0.0/16"
  subnet_count  = 2
}

output "subnet_ids" {
  description = "Subnet IDs from the networking module"
  value       = module.networking.private_subnet_ids
}
