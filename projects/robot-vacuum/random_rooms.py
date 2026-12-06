import random

oda_sayisi = int(input("Kaç oda olsun? "))
odalar = [random.choice(["kirli", "temiz"]) for _ in range(oda_sayisi)]
robot_konumu = 0

print("Başlangıç:", odalar)

while "kirli" in odalar:
    print("Robotun bulunduğu oda:", robot_konumu + 1)

    if odalar[robot_konumu] == "kirli":
        odalar[robot_konumu] = "temiz"
        print("Oda temizlendi.")
    else:
        print("Bu oda zaten temiz.")

    if "kirli" in odalar:
        robot_konumu = robot_konumu + 1
        print("Robot sağa ilerledi.")

print("Bütün odalar temiz. Robot durdu.")
print("Son durum:", odalar)

input("Çıkmak için Enter'a bas...")