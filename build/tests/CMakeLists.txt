# test-vae: Oobleck VAE decoder parity harness against the torch reference.
add_executable(test-vae test-vae.cpp)
link_ggml_backends(test-vae)

# test-lm: backbone AR path parity harness against the torch reference.
add_executable(test-lm test-lm.cpp)
link_ggml_backends(test-lm)

# Local addition: test-slider, the voice/genre slider parity harness.
add_executable(test-slider test-slider.cpp)
link_ggml_backends(test-slider)
add_executable(test-slider-unit test-slider-unit.cpp)
link_ggml_backends(test-slider-unit)
# Local addition: test-lora, the LoRA catalog and merge harness.
add_executable(test-lora test-lora.cpp)
link_ggml_backends(test-lora)

# test-nar: backbone NAR path parity harness against the torch reference.
add_executable(test-nar test-nar.cpp)
link_ggml_backends(test-nar)

# test-bpe: frozen tokenizer parity harness, pure CPU, no ggml.
add_executable(test-bpe test-bpe.cpp)
link_ggml_backends(test-bpe)

# test-sampling: AR sampling distribution parity harness, pure CPU, no ggml.
add_executable(test-sampling test-sampling.cpp)
target_include_directories(test-sampling PRIVATE ${CMAKE_SOURCE_DIR}/src)

# test-rng: PyTorch CPU generator parity harness, pure CPU, no ggml.
add_executable(test-rng test-rng.cpp)
target_include_directories(test-rng PRIVATE ${CMAKE_SOURCE_DIR}/src)

# test-draw: token draw parity harness, pure CPU, no ggml.
add_executable(test-draw test-draw.cpp)
target_include_directories(test-draw PRIVATE ${CMAKE_SOURCE_DIR}/src)

# test-sheetsage: SheetSage2 transcriber parity harness against the torch reference.
add_executable(test-sheetsage test-sheetsage.cpp)
target_link_libraries(test-sheetsage PRIVATE yyjson)
link_ggml_backends(test-sheetsage)

# test-tokenizer: audio tokenizer parity harness against the torch reference.
add_executable(test-tokenizer test-tokenizer.cpp)
target_link_libraries(test-tokenizer PRIVATE yyjson)
link_ggml_backends(test-tokenizer)

# Local addition: test-notation, the score's first bar against the recording's start (HERESY 2228), pure CPU, no model.
add_executable(test-notation test-notation.cpp)
target_include_directories(test-notation PRIVATE ${CMAKE_SOURCE_DIR}/src)

# Local addition: test-score-guard, the score guard (HERESY 1087), its key-line warning (HERESY 2433), a score's length and the music's floor
# never past the plan's end (HERESY 2830) and a plan with no note (HERESY 2832), pure CPU, no model; score-guard-cases.h holds real plans.
add_executable(test-score-guard test-score-guard.cpp)
target_include_directories(test-score-guard PRIVATE ${CMAKE_SOURCE_DIR}/src)

# Local addition: test-score-instrumental, an instrumental's vocal line moved to the instrument as the page moves it (HERESY 3499), pure CPU, no
# model; score-instrumental-cases.h holds the page's answers, test-score-instrumental.mjs compares over a whole library of scores.
add_executable(test-score-instrumental test-score-instrumental.cpp ${CMAKE_SOURCE_DIR}/src/request.cpp)
target_include_directories(test-score-instrumental PRIVATE ${CMAKE_SOURCE_DIR}/src)
target_link_libraries(test-score-instrumental PRIVATE yyjson)

# Local addition: test-nar-ladder, the decode ladder (HERESY 1768) never past the window of the sound half (HERESY 2851), pure CPU, no model.
add_executable(test-nar-ladder test-nar-ladder.cpp)
target_include_directories(test-nar-ladder PRIVATE ${CMAKE_SOURCE_DIR}/src)

# Local addition: test-kv-keep, the music cache kept as it grows (HERESY 3121), through the computer's memory or card to card when it is
# short (HERESY 3467), CPU only, no model.
add_executable(test-kv-keep test-kv-keep.cpp)
link_ggml_backends(test-kv-keep)

# Local addition: test-wav, a song's WAV names its sample format and holds the samples given (HERESY 3474), pure CPU, no model.
add_executable(test-wav test-wav.cpp)
target_include_directories(test-wav PRIVATE ${CMAKE_SOURCE_DIR}/src ${CMAKE_SOURCE_DIR})
target_link_libraries(test-wav PRIVATE Threads::Threads)

# Local addition: test-take-name, which name asked of the engine is a take's folder (HERESY 3501), pure CPU, no model; test-take-name.py asks the
# lab's rule of the same names, test-library-names.sh the server itself.
add_executable(test-take-name test-take-name.cpp)
target_include_directories(test-take-name PRIVATE ${CMAKE_SOURCE_DIR}/src)

# Local addition: test-vulkan-traits, what the engine decides from a card (HERESY 3525, 3528), no model, no kernel; with a card made up by
# fake-amd.c on Mesa's lavapipe where there is none.
add_executable(test-vulkan-traits test-vulkan-traits.cpp ${CMAKE_SOURCE_DIR}/src/request.cpp ${CMAKE_SOURCE_DIR}/src/model-store.cpp)
link_ggml_backends(test-vulkan-traits)
