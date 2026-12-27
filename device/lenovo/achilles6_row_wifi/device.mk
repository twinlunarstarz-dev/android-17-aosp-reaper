# Pure 64-bit product inheritance follows the verified padpro A17 pattern.
# No TARGET_2ND_ARCH is set: this product deliberately builds no 32-bit userspace.
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/generic_system.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/handheld_system_ext.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/telephony_system_ext.mk)

# The measured unit has approximately 1.76 GiB RAM; retain the low-RAM profile
# used by the padpro skeleton pending device-specific bring-up tuning.
$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults_512.mk)

# The backup contains no super partition; keep all images non-dynamic.
PRODUCT_USE_DYNAMIC_PARTITIONS := false

# Vendor blobs, HALs, fstab and init files are intentionally not invented here.
# They must be added from verified Lenovo image evidence before a device boot.
