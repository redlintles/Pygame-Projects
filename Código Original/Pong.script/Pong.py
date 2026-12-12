import pygame
from pygame.locals import *
from sys import exit
from Pong_sprites import *
from Pong_functions import *
from Gamelib import pause

pygame.init()

tela=pygame.display.set_mode((640,480))
pygame.display.set_caption("Pong")

clock=pygame.time.Clock()

b,gp1,p1,p2,pontos=desenhar()

while True:
    # Limita o jogo a FPS quadros por segundo e mede quanto tempo passou desde
    # o último quadro (em segundos). O limite de 0.05s evita que a bola dê um
    # salto enorme depois de uma pausa ou de a janela ser arrastada.
    dt=min(clock.tick(FPS)/1000,0.05)

    tela.fill((0,0,0))
    keys=pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type==QUIT:
            pygame.quit()
            exit()

        if event.type==KEYDOWN:
            if event.key==K_m:
                mute=ch_mute()
                Sons.set_volume(0.1) if not mute else None

            if event.key==K_p:
                pause(tela,fonte,{'%i'%pontos[0]:(200,240),'%i'%pontos[1]:(400,240)},mute,[(200,430),(360,430),(0,0,0),fonte1,True],gp1)
                clock.tick()  # descarta o tempo que o jogo ficou pausado

    mover_jogador(p1,keys,K_w,K_s,dt)
    mover_jogador(p2,keys,K_UP,K_DOWN,dt)

    if any((x==10 for x in pontos)):
        for i in gp1:
            i.kill()

        while True:
            for event in pygame.event.get():
                if event.type==QUIT:
                    pygame.quit()
                    exit()

            if pygame.key.get_pressed()[K_SPACE]:
                b,gp1,p1,p2,pontos=desenhar()
                clock.tick()
                break

            if pontos[0]==10:
                tela.blit(fonte1.render('Player 1 Ganhou!,Aperte Espaço Para Um Novo Jogo!',True,(255,255,255)),(60,240))

            elif pontos[1]==10:
                tela.blit(fonte1.render('Player 2 Ganhou!,Aperte Espaço Para Um Novo Jogo!',True,(255,255,255)),(60,240))

            pygame.display.flip()
            clock.tick(FPS)

        continue

    mover_bola(b,(p1,p2),dt)
    verificar_ponto(b,pontos)

    gp1.draw(tela)
    gp1.update()

    if mute:
        tela.blit(fonte1.render('Mutado!',True,(255,255,255)),(200,430))

    tela.blit(fonte.render('%i'%pontos[0],True,(255,255,255)),(200,240))
    tela.blit(fonte.render('%i'%pontos[1],True,(255,255,255)),(400,240))

    pygame.display.flip()
