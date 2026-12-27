/* HERESY 3526: Mesa's lavapipe dressed as an AMD card, so ggml's AMD branches run where there is none. Preloaded in front of the Vulkan loader
 * (Linux only, a test, never in a package). It changes what the device says of itself, and writes to stderr what ggml then asks for:
 *
 *   cc -shared -fPIC -Ivulkan-sdk/1.4.313.0/include -o fake-amd.so tests/fake-amd.c -ldl        (headers that know BF16: vulkan-compiler.sh)
 *   LD_PRELOAD=./fake-amd.so FAKE_AMD=rdna3 VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json <a program of build-vulkan>
 *
 *   FAKE_AMD          gcn, rdna1, rdna2, rdna3 (the default)
 *   FAKE_AMD_DRIVER   2.0.415: AMD's Windows driver of that number (with rdna1 it names no integer dot product, as that one does); unset: RADV
 *   FAKE_AMD_NOREBAR  1: the memory's heap out of the processor's sight but for a window of 256 MB
 *   FAKE_AMD_BESIDE   1: of two devices (two lavapipes) only the second is dressed so; the first says it is an NVIDIA card (2: an Intel one)
 *                     and is left as it is; with one device, that one
 *   FAKE_AMD_COOPMAT  1: matrix units of 16 x 16 x 16; 2: and BF16 in them. lavapipe has none: a kernel of theirs is written down and refused
 *
 * lavapipe's subgroups are of 8 whatever is asked (and a kernel sure of 64 writes past its arrays with 8), so a kernel that asks for a size is
 * written down and refused as well: what is tested is which one ggml asks for, never the sum.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <vulkan/vulkan.h>

static PFN_vkGetInstanceProcAddr real_gipa;
static VkInstance                inst;
static uint32_t                  dl_type = 0;   /* lavapipe's one memory type */

#define REAL(name) ((PFN_##name) real_gipa(inst, #name))

static int  is(const char * what) { const char * e = getenv("FAKE_AMD"); return !strcmp(e ? e : "rdna3", what); }
static int  on(const char * name) { const char * e = getenv(name); return e ? atoi(e) : 0; }
static int  windows(void) { return getenv("FAKE_AMD_DRIVER") != NULL; }

static VkPhysicalDevice first;                  /* the first device of the machine */
static int              other(VkPhysicalDevice d) { return on("FAKE_AMD_BESIDE") && d == first; }

static VKAPI_ATTR VkResult VKAPI_CALL devices(VkInstance i, uint32_t * n, VkPhysicalDevice * out) {
    VkResult r = REAL(vkEnumeratePhysicalDevices)(i, n, out);
    if (out && *n && r >= 0) {
        first = out[0];
    }
    return r;
}

static void dress(VkPhysicalDevice d, VkPhysicalDeviceProperties * p) {
    unsigned a = 2, b = 0, c = 416;
    if (other(d)) {
        p->vendorID   = on("FAKE_AMD_BESIDE") == 2 ? 0x8086 : 0x10de;
        p->deviceType = VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU;
        snprintf(p->deviceName, sizeof p->deviceName, on("FAKE_AMD_BESIDE") == 2 ? "Intel(R) Arc(TM) A000 (made up)" : "NVIDIA GeForce RTX 0000 (made up)");
        return;
    }
    p->vendorID   = 0x1002;
    p->deviceType = VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU;
    snprintf(p->deviceName, sizeof p->deviceName, windows() ? "AMD Radeon RX 0000 (made up)" : "AMD Radeon RX 0000 (RADV MADE UP)");
    if (windows()) {
        sscanf(getenv("FAKE_AMD_DRIVER"), "%u.%u.%u", &a, &b, &c);
        p->driverVersion = a << 22 | b << 12 | c;
    }
}

static VKAPI_ATTR void VKAPI_CALL props(VkPhysicalDevice d, VkPhysicalDeviceProperties * p) {
    REAL(vkGetPhysicalDeviceProperties)(d, p);
    dress(d, p);
}

static VKAPI_ATTR void VKAPI_CALL props2(VkPhysicalDevice d, VkPhysicalDeviceProperties2 * p) {
    REAL(vkGetPhysicalDeviceProperties2)(d, p);
    dress(d, &p->properties);
    if (other(d)) {
        return;
    }
    for (VkBaseOutStructure * s = p->pNext; s; s = s->pNext) {
        if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES) {
            VkPhysicalDeviceDriverProperties * q = (void *) s;
            q->driverID = windows() ? VK_DRIVER_ID_AMD_PROPRIETARY : VK_DRIVER_ID_MESA_RADV;
            strcpy(q->driverName, windows() ? "AMD proprietary driver" : "radv");
        } else if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_CORE_PROPERTIES_AMD) {
            ((VkPhysicalDeviceShaderCorePropertiesAMD *) s)->wavefrontsPerSimd = is("rdna1") ? 20 : 16;
        } else if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_SIZE_CONTROL_PROPERTIES) {
            VkPhysicalDeviceSubgroupSizeControlProperties * q = (void *) s;
            q->minSubgroupSize = is("gcn") ? 64 : 32;
            q->maxSubgroupSize = 64;
        } else if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_PROPERTIES) {
            ((VkPhysicalDeviceSubgroupProperties *) s)->subgroupSize = 64;
        } else if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_PROPERTIES) {
            ((VkPhysicalDeviceVulkan11Properties *) s)->subgroupSize = 64;
        } else if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_INTEGER_DOT_PRODUCT_PROPERTIES) {
            ((VkPhysicalDeviceShaderIntegerDotProductProperties *) s)->integerDotProduct4x8BitPackedMixedSignednessAccelerated = is("rdna3");
        }
    }
}

static int hidden(const char * name) { return windows() && is("rdna1") && !strcmp(name, "VK_KHR_shader_integer_dot_product"); }

static VKAPI_ATTR VkResult VKAPI_CALL extensions(VkPhysicalDevice d, const char * layer, uint32_t * n, VkExtensionProperties * out) {
    static VkExtensionProperties all[512];
    uint32_t                     have = 500, k = 0;
    if (other(d)) {
        return REAL(vkEnumerateDeviceExtensionProperties)(d, layer, n, out);
    }
    VkResult                     r = REAL(vkEnumerateDeviceExtensionProperties)(d, layer, &have, all);
    if (r < 0) {
        return r;
    }
    for (uint32_t i = 0; i < have; i++) {
        if (!hidden(all[i].extensionName) && strcmp(all[i].extensionName, "VK_KHR_cooperative_matrix")) {
            all[k++] = all[i];
        }
    }
    memset(&all[k], 0, sizeof all[k]);
    strcpy(all[k++].extensionName, "VK_AMD_shader_core_properties");
    if (on("FAKE_AMD_COOPMAT")) {
        memset(&all[k], 0, sizeof all[k]);
        strcpy(all[k++].extensionName, "VK_KHR_cooperative_matrix");
    }
    if (on("FAKE_AMD_COOPMAT") > 1) {
        memset(&all[k], 0, sizeof all[k]);
        strcpy(all[k++].extensionName, "VK_KHR_shader_bfloat16");
    }
    if (!out) {
        *n = k;
        return VK_SUCCESS;
    }
    uint32_t give = *n < k ? *n : k;
    memcpy(out, all, give * sizeof *out);
    *n = give;
    return give < k ? VK_INCOMPLETE : VK_SUCCESS;
}

static VKAPI_ATTR void VKAPI_CALL features2(VkPhysicalDevice d, VkPhysicalDeviceFeatures2 * f) {
    REAL(vkGetPhysicalDeviceFeatures2)(d, f);
    if (other(d)) {
        return;
    }
    for (VkBaseOutStructure * s = f->pNext; s; s = s->pNext) {
        if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_COOPERATIVE_MATRIX_FEATURES_KHR) {
            ((VkPhysicalDeviceCooperativeMatrixFeaturesKHR *) s)->cooperativeMatrix = on("FAKE_AMD_COOPMAT") > 0;
        } else if (s->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_BFLOAT16_FEATURES_KHR) {
            ((VkPhysicalDeviceShaderBfloat16FeaturesKHR *) s)->shaderBFloat16Type              = on("FAKE_AMD_COOPMAT") > 1;
            ((VkPhysicalDeviceShaderBfloat16FeaturesKHR *) s)->shaderBFloat16CooperativeMatrix = on("FAKE_AMD_COOPMAT") > 1;
        }
    }
}

VKAPI_ATTR void VKAPI_CALL vkGetPhysicalDeviceFeatures2(VkPhysicalDevice d, VkPhysicalDeviceFeatures2 * f) { features2(d, f); }   /* ggml calls it by name too */

static VKAPI_ATTR VkResult VKAPI_CALL coopmats(VkPhysicalDevice d, uint32_t * n, VkCooperativeMatrixPropertiesKHR * p) {
    static const VkComponentTypeKHR t[3][2] = { { VK_COMPONENT_TYPE_FLOAT16_KHR, VK_COMPONENT_TYPE_FLOAT32_KHR },
                                                { VK_COMPONENT_TYPE_FLOAT16_KHR, VK_COMPONENT_TYPE_FLOAT16_KHR },
                                                { VK_COMPONENT_TYPE_BFLOAT16_KHR, VK_COMPONENT_TYPE_FLOAT32_KHR } };
    (void) d;
    uint32_t have = on("FAKE_AMD_COOPMAT") > 1 ? 3 : 2;
    for (uint32_t i = 0; p && i < have && i < *n; i++) {
        p[i].MSize = p[i].NSize = p[i].KSize = 16;
        p[i].AType = p[i].BType = t[i][0];
        p[i].CType = p[i].ResultType = t[i][1];
        p[i].saturatingAccumulation  = VK_FALSE;
        p[i].scope                   = VK_SCOPE_SUBGROUP_KHR;
    }
    *n = have;
    return VK_SUCCESS;
}

static VKAPI_ATTR void VKAPI_CALL memory(VkPhysicalDevice d, VkPhysicalDeviceMemoryProperties * m) {
    REAL(vkGetPhysicalDeviceMemoryProperties)(d, m);
    if (on("FAKE_AMD_NOREBAR") && !other(d)) {   /* heap 0 the card's, heap 1 the window; types: the card's own, the window, the computer's */
        const VkMemoryPropertyFlags seen = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
        VkMemoryHeap                own  = m->memoryHeaps[0];
        own.flags                        = VK_MEMORY_HEAP_DEVICE_LOCAL_BIT;
        m->memoryHeapCount               = 3;
        m->memoryHeaps[0]                = own;
        m->memoryHeaps[1]                = own;
        m->memoryHeaps[1].size           = 256u << 20;
        m->memoryHeaps[2]                = own;
        m->memoryHeaps[2].flags          = 0;
        m->memoryTypeCount               = 3;
        m->memoryTypes[0]                = (VkMemoryType) { VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT, 0 };
        m->memoryTypes[1]                = (VkMemoryType) { VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT | seen, 1 };
        m->memoryTypes[2]                = (VkMemoryType) { seen | VK_MEMORY_PROPERTY_HOST_CACHED_BIT, 2 };
    }
}

static VKAPI_ATTR void VKAPI_CALL memory2(VkPhysicalDevice d, VkPhysicalDeviceMemoryProperties2 * m) {
    REAL(vkGetPhysicalDeviceMemoryProperties2)(d, m);
    memory(d, &m->memoryProperties);
}

static VKAPI_ATTR void VKAPI_CALL needs(VkDevice d, VkBuffer b, VkMemoryRequirements * r) {
    REAL(vkGetBufferMemoryRequirements)(d, b, r);
    if (on("FAKE_AMD_NOREBAR")) {
        r->memoryTypeBits = 7;
    }
}

static VKAPI_ATTR VkResult VKAPI_CALL allocate(VkDevice d, const VkMemoryAllocateInfo * info, const VkAllocationCallbacks * a, VkDeviceMemory * m) {
    VkMemoryAllocateInfo i = *info;
    if (on("FAKE_AMD_NOREBAR")) {
        static const char * where[] = { "the card's own memory", "the 256 MB window", "the computer's memory" };
        fprintf(stderr, "fake-amd: %llu bytes in %s\n", (unsigned long long) i.allocationSize, where[i.memoryTypeIndex % 3]);
        i.memoryTypeIndex = dl_type;
    }
    return REAL(vkAllocateMemory)(d, &i, a, m);
}

static VKAPI_ATTR VkResult VKAPI_CALL create_device(VkPhysicalDevice p, const VkDeviceCreateInfo * info, const VkAllocationCallbacks * a, VkDevice * out) {
    VkDeviceCreateInfo i = *info;
    const char *       names[256];
    uint32_t           n = 0;
    for (uint32_t k = 0; k < i.enabledExtensionCount && n < 256; k++) {
        if (strcmp(i.ppEnabledExtensionNames[k], "VK_KHR_cooperative_matrix") && strcmp(i.ppEnabledExtensionNames[k], "VK_AMD_shader_core_properties") &&
            strcmp(i.ppEnabledExtensionNames[k], "VK_KHR_shader_bfloat16")) {
            names[n++] = i.ppEnabledExtensionNames[k];
        }
    }
    i.enabledExtensionCount   = n;
    i.ppEnabledExtensionNames = names;
    for (VkBaseOutStructure * s = (void *) &i; s && s->pNext; s = s->pNext) {
        while (s->pNext && (s->pNext->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_COOPERATIVE_MATRIX_FEATURES_KHR ||
                            s->pNext->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_BFLOAT16_FEATURES_KHR)) {
            s->pNext = s->pNext->pNext;
        }
        if (!s->pNext) {
            break;
        }
    }
    return REAL(vkCreateDevice)(p, &i, a, out);
}

static VkShaderModule matrix_module;   /* the last module made, when it asks for matrix units: ggml makes a kernel of a module at once */

static VKAPI_ATTR VkResult VKAPI_CALL module(VkDevice d, const VkShaderModuleCreateInfo * info, const VkAllocationCallbacks * a, VkShaderModule * m) {
    static const uint32_t nothing[] = { 0x07230203, 0x00010000, 0, 5, 0,                                /* a kernel that does nothing, in its place */
                                        2 << 16 | 17, 1, 3 << 16 | 14, 0, 1,                           /* Shader; Logical GLSL450 */
                                        5 << 16 | 15, 5, 1, 0x6e69616d, 0,                             /* GLCompute %1 "main" */
                                        6 << 16 | 16, 1, 17, 1, 1, 1,                                  /* LocalSize 1 1 1 */
                                        2 << 16 | 19, 2, 3 << 16 | 33, 3, 2,                           /* void; void() */
                                        5 << 16 | 54, 2, 1, 0, 3, 2 << 16 | 248, 4, 1 << 16 | 253, 1 << 16 | 56 };
    int                   matrix    = 0;
    for (size_t i = 5; i + 1 < info->codeSize / 4 && info->pCode[i] == (2 << 16 | 17); i += 2) {
        matrix |= info->pCode[i + 1] == 6022;                                                          /* CooperativeMatrixKHR */
    }
    VkShaderModuleCreateInfo i = *info;
    if (matrix) {
        i.pCode    = nothing;
        i.codeSize = sizeof nothing;
    }
    VkResult r    = REAL(vkCreateShaderModule)(d, &i, a, m);
    matrix_module = matrix ? *m : VK_NULL_HANDLE;
    return r;
}

static VKAPI_ATTR VkResult VKAPI_CALL pipelines(VkDevice d, VkPipelineCache c, uint32_t n, const VkComputePipelineCreateInfo * info,
                                                const VkAllocationCallbacks * a, VkPipeline * out) {
    const VkComputePipelineCreateInfo one  = info[0];
    uint32_t                          size = 0;
    const VkBaseInStructure *   x = one.stage.pNext;
    if (x && x->sType == VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO) {
        size = ((const VkPipelineShaderStageRequiredSubgroupSizeCreateInfo *) x)->requiredSubgroupSize;
    }
    fprintf(stderr, "fake-amd: kernel: subgroup %u, constants", size);
    const VkSpecializationInfo * s = one.stage.pSpecializationInfo;
    for (uint32_t k = 0; s && k < s->mapEntryCount && k < 24; k++) {
        uint32_t v = 0;
        memcpy(&v, (const char *) s->pData + s->pMapEntries[k].offset, 4);
        fprintf(stderr, " %u", v);
    }
    fprintf(stderr, "\n");
    if (size > 8 || (matrix_module && one.stage.module == matrix_module)) {
        return VK_ERROR_UNKNOWN;
    }
    return REAL(vkCreateComputePipelines)(d, c, n, info, a, out);
}

static PFN_vkVoidFunction ours(const char * name) {
    static const struct { const char * name; void * f; } list[] = {
        { "vkEnumeratePhysicalDevices", devices },
        { "vkGetPhysicalDeviceProperties", props },
        { "vkGetPhysicalDeviceProperties2", props2 },
        { "vkGetPhysicalDeviceProperties2KHR", props2 },
        { "vkEnumerateDeviceExtensionProperties", extensions },
        { "vkGetPhysicalDeviceFeatures2", features2 },
        { "vkGetPhysicalDeviceFeatures2KHR", features2 },
        { "vkGetPhysicalDeviceCooperativeMatrixPropertiesKHR", coopmats },
        { "vkGetPhysicalDeviceMemoryProperties", memory },
        { "vkGetPhysicalDeviceMemoryProperties2", memory2 },
        { "vkGetPhysicalDeviceMemoryProperties2KHR", memory2 },
        { "vkGetBufferMemoryRequirements", needs },
        { "vkAllocateMemory", allocate },
        { "vkCreateDevice", create_device },
        { "vkCreateComputePipelines", pipelines },
        { "vkCreateShaderModule", module },
    };
    for (size_t i = 0; i < sizeof list / sizeof *list; i++) {
        if (!strcmp(name, list[i].name)) {
            return (PFN_vkVoidFunction) list[i].f;
        }
    }
    return NULL;
}

VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetInstanceProcAddr(VkInstance i, const char * name) {
    if (!real_gipa) {
        real_gipa = (PFN_vkGetInstanceProcAddr) dlsym(RTLD_NEXT, "vkGetInstanceProcAddr");
    }
    if (i) {
        inst = i;
    }
    PFN_vkVoidFunction f = i ? ours(name) : NULL;
    return f ? f : real_gipa(i, name);
}
