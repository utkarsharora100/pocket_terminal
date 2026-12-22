# Included after the pinned upstream lgpio Makefile.
# Use its own object list; neither the daemon nor Python bindings are needed.
liblgpio.a: $(OBJ_LGPIO)
	$(AR) rcs $@ $(OBJ_LGPIO)
