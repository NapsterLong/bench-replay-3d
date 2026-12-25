"""Create scene and marker template crops without modifying the input videos."""

from base import *


def main():
    for i, v in [(3, 1), (3, 2), (11, 2)]:
        vid = Video(i, v)
        im = vid.at(vid.t[-1] * 0.46)
        cv2.imwrite(str(R / f"base{i}-{v}.jpg"), im)
        if v == 2:
            y = vid.at(16.0 if i == 3 else 29.0)[400:930, :580].copy()
            for yy in range(0, 530, 50):
                for x in range(50, 580, 50):
                    cv2.drawMarker(y, (x, yy), (0, 90, 248), 0, 6, 1)
            cv2.imwrite(str(R / f"tip{i}.jpg"), y)
        vid.close()


if __name__ == "__main__":
    main()
