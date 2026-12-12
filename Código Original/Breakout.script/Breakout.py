import pygame,os,pickle
from pygame.locals import *
from sys import exit,path
from Breakout_Sprites import *
from Breakout_Functions import *
from random import choice as c
from Gamelib import *

pygame.init()

tela=pygame.display.set_mode((640,480))
pygame.display.set_caption('Breakout')

fonte=pygame.font.SysFont('arial',27,True,True)

maxpt=checkMax()

clock=pygame.time.Clock()

gp_rect,ball,player,gp_ball,gp_player,pontos=define(0)

while True:
    # Limita o jogo a FPS quadros por segundo e mede quanto tempo passou desde
    # o último quadro (em segundos). O limite de 0.05s evita que a bola dê um
    # salto enorme depois de uma pausa ou de a janela ser arrastada.
    dt=min(clock.tick(FPS)/1000,0.05)

    tela.fill((0,0,0))

    for event in pygame.event.get():
        if event.type==QUIT:
            pygame.quit()
            exit()

        if event.type==KEYDOWN:
            if event.key==K_m:
                mute=ch_mute()
                Sons.set_volume(0.1) if not mute else None

            if event.key==K_p:
                pause(tela,fonte,{'Pontos:%i'%pontos:(0,450),'Maxpt:%i'%maxpt:(520,450)},mute,[(260,450),(250,260),(0,0,0)],gp_rect,gp_ball,gp_player)
                clock.tick()  # descarta o tempo que o jogo ficou pausado

    maxpt=updateMax(pontos,maxpt)
    
    if bola_perdida(ball):
        delete(gp_rect,gp_ball,gp_player)

        while True:
            for event in pygame.event.get():
                if event.type==QUIT:
                    pygame.quit()
                    exit()
            tela.fill((0,0,0))
            texto_centralizado(tela,'Você Perdeu!',215)
            texto_centralizado(tela,'Aperte Espaço para jogar de novo',260)
            texto_centralizado(tela,'Pontos: %i'%pontos,305)
            pygame.display.flip() 
            clock.tick(FPS)

            if pygame.key.get_pressed()[K_SPACE]:
                gp_rect,ball,player,gp_ball,gp_player,pontos=define(0)
                clock.tick()
                break
    
    elif len(gp_rect)==0:
        delete(gp_rect,gp_ball,gp_player)

        maxpt=updateMax(pontos,maxpt)

        while True:
            for event in pygame.event.get():
                if event.type==QUIT:
                    pygame.quit()
                    exit()
        
            tela.fill((0,0,0))
            texto_centralizado(tela,'Você Ganhou!',215)
            texto_centralizado(tela,'Aperte Espaço para jogar de novo',260)
            texto_centralizado(tela,'Pontos: %i'%pontos,305)
            pygame.display.flip() 
            clock.tick(FPS)

            if pygame.key.get_pressed()[K_SPACE]:
                gp_rect,ball,player,gp_ball,gp_player=define(1)
                clock.tick()
                break
        
    move_player(player,ball,dt)
    pontos=mover_bola(ball,player,gp_rect,pontos,dt)

    groupCall(('draw',tela),gp_rect,gp_player,gp_ball)
    groupCall('update',gp_rect,gp_player,gp_ball)

    tela.blit(fonte.render('Pontos:%i'%pontos,False,(255,255,255)),(0,450))
    tela.blit(fonte.render('Maxpt:%i'%maxpt,False,(255,255,255)),(520,450))

    if mute: tela.blit(fonte.render('Mutado!',False,(255,255,255)),(260,450))

    pygame.display.flip()
    
    

