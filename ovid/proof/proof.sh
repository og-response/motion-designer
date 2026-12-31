#!/usr/bin/env bash
# Decode what the encoder wrote with ffmpeg and compare every pixel with the
# pictures the encoder says a decoder shows; and read PNG files of each kind
# that ffmpeg wrote. ffmpeg is needed only here.
set -euo pipefail
dir=$(mktemp -d); trap 'rm -rf "$dir"' EXIT
native=$dir; command -v cygpath >/dev/null && native=$(cygpath -m "$dir")
kinds="rgb24 rgba gray pal8 rgb48be ya8 rgba64be gray16be"
# Pixels as the canvas keeps them: 8 bits, blue first, colour times alpha.
canvas='binmode STDIN; binmode STDOUT; my @v = unpack($w == 16 ? "n*" : "C*", <STDIN>);
    @v = map { ($_ * 255 + 32895) >> 16 } @v if $w == 16;
    for (my $i = 0; $i < @v; $i += 4) { $v[$_] = int(($v[$_] * $v[$i + 3] + 127) / 255) for $i .. $i + 2; @v[$i, $i + 2] = @v[$i + 2, $i] }
    print pack "C*", @v'
for k in $kinds; do
    ffmpeg -v error -f lavfi -i "testsrc2=s=203x131,format=gbrap,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='X+Y/4'" -frames:v 1 -pix_fmt "$k" -pred mixed -y "$dir/$k.png"
    case $k in
        *be) w=16; f=rgba64be ;;
        *) w=8; f=rgba ;;
    esac
    ffmpeg -v error -i "$dir/$k.png" -f rawvideo -pix_fmt $f - | perl -0777 -se "$canvas" -- -w=$w >"$dir/$k.want"
done
blood run ovid_proof.main --release -- "$native"
bad=0
for f in "$dir"/*.mp4; do
    n=$(basename "$f" .mp4)
    log=$(ffmpeg -v warning -err_detect explode -i "$f" -f rawvideo -pix_fmt yuv420p -y "$dir/$n.out" 2>&1) || true
    if [ -z "$log" ] && cmp "$dir/$n.out" "$dir/$n.yuv"; then echo "ok   $n"; else echo "FAIL $n: $(head -3 <<<"$log")"; bad=1; fi
done
for k in $kinds; do if cmp "$dir/$k.got" "$dir/$k.want"; then echo "ok   $k.png"; else bad=1; fi; done
# Sound is not kept bit for bit: ffmpeg measures how far the error is below it.
sdr=$(ffmpeg -v info -i "$dir/qp51.mp4" -f f32le -ar 48000 -ac 2 -i "$dir/sound.f32" -lavfi '[0:a]aresample=48000,aformat=flt:channel_layouts=stereo[a];[1:a]aformat=flt:channel_layouts=stereo[b];[b][a]asdr' -f null - 2>&1 | grep -E 'SDR ch|rror' | sed 's/.*SDR/SDR/' | tr '\n' ' ')
echo "sound: $sdr"
[ "$(grep -oE '[0-9]+\.[0-9]+ dB' <<<"$sdr" | awk '$1 >= 15' | wc -l)" = 2 ] || bad=1
exit $bad
