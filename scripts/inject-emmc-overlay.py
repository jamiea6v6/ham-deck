p = '/tmp/arkboot/boot.ini'
s = open(p).read()
assert 'rk3326-emmc.dtbo' not in s, 'already injected'
a = 'setenv dtb_loadaddr "0x01f00000"\n'
assert s.count(a) == 1, f'dtb_loadaddr line count={s.count(a)}'
s = s.replace(a, a + 'setenv dtbo_loadaddr "0x01f30000"\n', 1)
b = 'load mmc 1:1 ${dtb_loadaddr} rk3326-xf40h-linux.dtb\n'
assert s.count(b) == 1, f'load dtb line count={s.count(b)}'
s = s.replace(b, b +
    'load mmc 1:1 ${dtbo_loadaddr} consoles/dtbo/rk3326-emmc.dtbo\n'
    'fdt addr ${dtb_loadaddr}\n'
    'fdt resize 8192\n'
    'fdt apply ${dtbo_loadaddr}\n', 1)
open(p, 'w').write(s)
print('INJECTED OK')
