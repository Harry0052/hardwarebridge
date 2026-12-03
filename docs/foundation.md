# Foundation choices

The direct C11 and host-compiler approach makes the pure transition rules observable without a board. A callback separates sensor I/O from state. Python's standard library suffices for this strict fixed schema and runs without network dependencies.
[Renode](https://github.com/renode/renode) is a strong future integration for CPU/peripheral emulation, and [ESP-IDF](https://www.espressif.com/products/sdks/esp-idf) is the appropriate path for an ESP32 adapter. Neither is used or claimed tested. No electrical or physical model is required to validate a specified software transition.
