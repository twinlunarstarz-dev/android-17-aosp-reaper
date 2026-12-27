# Product content for padpro. Mirrors the verified-in-tree aosp_arm64 inheritance
# chain MINUS every GSI/emulator-specific construct named in plan v2 sec.1.1
# (gsi_release.mk, relaxed artifact-path gate, SOONG_DEFINED_SYSTEM_IMAGE,
# AB_OTA_UPDATER, Virtualization/pKVM apex inherit).

# Pure 64-bit: core_64_bit_only.mk is the in-tree mechanism for 64-bit-only
# products (plan v2 sec.1.2 ABI policy; owner FULL 64-BIT LOCK). core_64_bit.mk
# was rejected because it forces ro.zygote=zygote64_32 (verified live).
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)

$(call inherit-product, $(SRC_TARGET_DIR)/product/generic_system.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/handheld_system_ext.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/telephony_system_ext.mk)

# Low-RAM Go profile for the measured ~921 MB device reality (plan v2 sec.2.4).
# go_defaults_512.mk carries go_defaults_512.prop (ro.lmk.medium=700,
# dalvik.vm.madvise-random=true) via TARGET_SYSTEM_PROP (verified live).
$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults_512.mk)

# Renderer R1 per plan v2 sec.3.2: drm_hwcomposer AIDL composer3 HAL +
# SwiftShader Vulkan ICD library + generated ICD json into vendor image.
PRODUCT_PACKAGES += \
    android.hardware.composer.hwc3-service.drm \
    vulkan.pastel \
    vk_swiftshader_icd_padpro_json

# RenderEngine Vulkan backend selector (plan v2 sec.3.2; knob deprecated at r2
# SurfaceFlinger.cpp:1002 — runtime verification is M0/M3, OQ-4 stays open).
# Single-DRM-card forcing follows the cuttlefish precedent (shared/graphics/
# device_vendor.mk, verified live) for virtio-gpu card0 rigs.
PRODUCT_VENDOR_PROPERTIES += \
    debug.renderengine.backend=skiavkthreaded \
    vendor.hwc.drm.device=/dev/dri/card0
