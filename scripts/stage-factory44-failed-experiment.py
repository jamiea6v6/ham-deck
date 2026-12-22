import sys
p = '/tmp/arkboot/boot.ini'
s = open(p).read()
factory_has_symbols = '__symbols__' in open('/tmp/xf40h-dtb-work/dts/factory-rf3640g4ka.dts').read()
print('factory DTB has __symbols__:', factory_has_symbols)
lines = [
 'setenv dtbo_loadaddr "0x01f30000"\n',
 'load mmc 1:1 ${dtbo_loadaddr} consoles/dtbo/rk3326-emmc.dtbo\n',
 'fdt addr ${dtb_loadaddr}\n',
 'fdt resize 8192\n',
 'fdt apply ${dtbo_loadaddr}\n',
]
if not factory_has_symbols:
    for l in lines:
        assert s.count(l) == 1, f'count {s.count(l)} for {l!r}'
        s = s.replace(l, '', 1)
    open(p, 'w').write(s)
    print('dtbo lines REMOVED')
else:
    print('dtbo lines KEPT')
