import pygame
from pygame.locals import *
from Pong_sprites import *
import os
import math
import random
from Gamelib import *

pygame.init()
pygame.mixer.init()

fonte=pygame.font.SysFont('arial',50,True,True)
fonte1=pygame.font.SysFont('arial',20,True,True)

som=pygame.mixer.Sound

with open('./Config.pck','rb') as arq:
    vol=pickle.load(arq)
    if vol<0.1:
        mute=True
    else:
        mute=False

Sons=Sound_group(vol,
    CJ=som('./Sons/CJ.wav'),
    CP=som('./Sons/CP.wav'),
    MP=som('./Sons/MP.wav')
)

# --- Constantes de física ---------------------------------------------------
# Todas as velocidades estão em pixels por SEGUNDO e são multiplicadas pelo
# tempo do quadro (dt). Assim o jogo roda na mesma velocidade em qualquer
# máquina, independente de quantos quadros por segundo ela consegue desenhar.

FPS=60
LARGURA,ALTURA=640,480
CENTRO=(LARGURA//2,ALTURA//2)

VEL_JOGADOR=360         # velocidade das raquetes
VEL_INICIAL=300         # velocidade da bola no saque
VEL_MAXIMA=750          # limite de velocidade da bola
ACELERACAO=1.06         # a bola fica 6% mais rápida a cada rebatida
ANGULO_MAXIMO=60        # ângulo máximo (graus) ao rebater na ponta da raquete
ANGULO_SAQUE=30         # ângulo máximo (graus) do saque
PASSO_MAXIMO=4          # a bola nunca anda mais que isso por sub-passo (evita atravessar objetos)

LIMITE_CIMA,LIMITE_BAIXO=16,460  # bordas internas das paredes

def ch_mute():
    global mute
    mute=not(mute)
    return mute

def tocar(nome):
    '''
    Toca um som caso o jogo não esteja mutado
    '''

    if not mute:
        Sons.sounds[nome].play()

def sacar(b):
    '''
    Coloca a bola no centro e a lança para um lado aleatório com um ângulo aleatório
    '''

    b.pos.update(CENTRO)
    b.sync_rect()

    angulo=math.radians(random.uniform(-ANGULO_SAQUE,ANGULO_SAQUE))
    direcao=random.choice([1,-1])
    b.vel.update(direcao*VEL_INICIAL*math.cos(angulo),VEL_INICIAL*math.sin(angulo))

def mover_jogador(jogador,keys,cima,baixo,dt):
    '''
    Move uma raquete de acordo com as teclas pressionadas, sem deixá-la entrar nas paredes
    '''

    if keys[cima]:
        jogador.rect.y-=round(VEL_JOGADOR*dt)

    elif keys[baixo]:
        jogador.rect.y+=round(VEL_JOGADOR*dt)

    jogador.rect.top=max(jogador.rect.top,LIMITE_CIMA)
    jogador.rect.bottom=min(jogador.rect.bottom,LIMITE_BAIXO)

def rebater(b,jogador):
    '''
    Rebate a bola na raquete.
    O ângulo de saída depende de onde a bola bateu: no centro ela volta reta,
    nas pontas ela sai inclinada. A cada rebatida a bola acelera um pouco.
    '''

    alcance=(jogador.rect.height+b.rect.height)/2
    deslocamento=(b.pos.y-jogador.rect.centery)/alcance
    deslocamento=max(-1,min(1,deslocamento))

    angulo=math.radians(deslocamento*ANGULO_MAXIMO)
    velocidade=min(b.vel.length()*ACELERACAO,VEL_MAXIMA)

    direcao=1 if jogador.rect.centerx<CENTRO[0] else -1
    b.vel.update(direcao*velocidade*math.cos(angulo),velocidade*math.sin(angulo))

    # Tira a bola de dentro da raquete para ela não "grudar"
    if direcao==1:
        b.rect.left=jogador.rect.right
    else:
        b.rect.right=jogador.rect.left
    b.sync_pos()

def mover_bola(b,jogadores,dt):
    '''
    Move a bola e trata as colisões com as paredes e as raquetes.

    O movimento é dividido em pequenos sub-passos para a bola nunca atravessar
    um objeto, e cada eixo é resolvido separadamente: no eixo Y a bola só pode
    bater nas paredes, e no eixo X só nas raquetes.
    '''

    distancia=b.vel.length()*dt
    passos=max(1,math.ceil(distancia/PASSO_MAXIMO))

    for _ in range(passos):
        # Recalculado a cada sub-passo, pois a velocidade muda nas colisões
        passo=b.vel*dt/passos

        # Eixo Y: paredes de cima e de baixo
        b.pos.y+=passo.y
        b.sync_rect()

        if b.rect.top<LIMITE_CIMA and b.vel.y<0:
            b.rect.top=LIMITE_CIMA
            b.vel.y*=-1
            b.sync_pos()
            tocar('CP')

        elif b.rect.bottom>LIMITE_BAIXO and b.vel.y>0:
            b.rect.bottom=LIMITE_BAIXO
            b.vel.y*=-1
            b.sync_pos()
            tocar('CP')

        # Eixo X: raquetes
        b.pos.x+=passo.x
        b.sync_rect()

        for jogador in jogadores:
            if not b.rect.colliderect(jogador.rect):
                continue

            # Só rebate se a bola estiver indo em direção à raquete e ainda
            # estiver na frente dela. Isso evita a bola ficar presa batendo
            # várias vezes dentro da raquete.
            if jogador.rect.centerx<CENTRO[0]:
                indo_para_raquete=b.vel.x<0 and b.rect.centerx>jogador.rect.centerx
            else:
                indo_para_raquete=b.vel.x>0 and b.rect.centerx<jogador.rect.centerx

            if indo_para_raquete:
                rebater(b,jogador)
                tocar('CJ')

def verificar_ponto(b,pontos):
    '''
    Verifica se a bola saiu pela esquerda ou pela direita da tela, marca o ponto e saca de novo
    '''

    if b.rect.right<0:
        pontos[1]+=1

    elif b.rect.left>LARGURA:
        pontos[0]+=1

    else:
        return

    tocar('MP')
    sacar(b)

def desenhar():
    '''
    Responsável por desenhar os elementos da tela numa posição fixa e definir algumas váriaveis básicas
    '''

    ball=Ball(CENTRO)
    p1,p2=Player((10,240)),Player((630,240))
    gp1=pygame.sprite.LayeredUpdates()

    gp1.add([ball,p1,p2,Wall((0,0)),Wall((0,460)),Center((320,238))])

    gp1.change_layer(ball,1)

    sacar(ball)
    pontos=[0,0]

    return ball,gp1,p1,p2,pontos
