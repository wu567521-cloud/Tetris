def special_block():
    import random
    num = random.randint(1, 4)
    if(num==1 or num==2):
        return 1
    elif(num==3):
        return 2
    elif(num==4):
        return 3
