"""Windows 11 GPU monitor. Requires Python 3.10+ and the NVIDIA driver.

Run from the windows folder with py monitor.py --game CS2 --mode nvenc
Start OBS recording separately. Stop with Ctrl+C. Logs are local CSV files.
"""
import argparse
import csv
import os
from datetime import datetime
from pathlib import Path
import subprocess
import sys

QUERY = ("name", "utilization.gpu", "utilization.encoder", "memory.used",
         "memory.total", "temperature.gpu", "power.draw", "clocks.current.graphics")
HEADER = ("local_time", "gpu", "gpu_pct", "encoder_pct", "used_mib",
          "total_mib", "temperature_c", "power_w", "graphics_mhz")


def find_smi():
    for base, relative in (("SystemRoot", "System32"),
                           ("ProgramFiles", "NVIDIA Corporation/NVSMI")):
        if base in os.environ:
            path = Path(os.environ[base]) / relative / "nvidia-smi.exe"
            if path.is_file():
                return path
    raise FileNotFoundError("Cannot find nvidia-smi.exe. Check the NVIDIA driver installation.")


def parse(line):
    cells = next(csv.reader([line], skipinitialspace=True))
    if len(cells) != len(QUERY):
        raise ValueError(f"Unexpected nvidia-smi output: {line.strip()}")
    values = []
    for cell in cells[1:]:
        try:
            values.append(float(cell))
        except ValueError:
            values.append(None)
    return cells[0], values


def capture(lines, output):
    writer = csv.writer(output)
    writer.writerow(HEADER)
    count = 0
    for line in lines:
        name, values = parse(line)
        if not count:
            print(name, '| -- means unavailable | Ctrl+C to stop')
        now = datetime.now().astimezone()
        writer.writerow([now.isoformat(timespec='milliseconds'), name, *values])
        output.flush()
        gpu, enc, used, total, temp, power, clock = [
            '--' if v is None else f'{v:g}' for v in values]
        print(f'{now:%H:%M:%S}  GPU {gpu}%  NVENC {enc}%  VRAM {used}/{total} MiB'
              f'  {temp} C  {power} W  {clock} MHz', flush=True)
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', choices=['CS2', 'R6', 'PUBG'], required=True)
    parser.add_argument('--mode', choices=['off', 'nvenc'], required=True,
                        help='Recording label only. Control recording in OBS.')
    parser.add_argument('--gpu', type=int, default=0, help='NVIDIA GPU index')
    args = parser.parse_args()
    command = [str(find_smi()), '-i', str(args.gpu), '--query-gpu=' + ','.join(QUERY),
               '--format=csv,noheader,nounits', '-l', '1']
    path = Path(f'{args.game}-{args.mode}-{datetime.now():%Y%m%d-%H%M%S-%f}.csv')
    with path.open('x', newline='', encoding='utf-8') as output:
        print('Logging to', path.absolute())
        with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process:
            try:
                count = capture(process.stdout, output)
                if process.wait() or not count:
                    raise RuntimeError('GPU query failed. Check the GPU index and driver.')
            finally:
                if process.poll() is None:
                    process.kill()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped.')
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
