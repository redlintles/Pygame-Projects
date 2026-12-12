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

def texto_centralizado(tela,fonte,texto,y):
    '''
    Desenha um texto centralizado na horizontal, com o centro na altura y
    '''

    superficie=fonte.render(texto,True,(255,255,255))
    tela.blit(superficie,superficie.get_rect(center=(LARGURA//2,y)))

def sacar(b):
    '''
    Coloca a bola no centro e a lança para um lado aleatório com um ângulo aleatório
    '''

    b.pos.update(CENTRO)
    b.sync_rect()

    angulo=math.radians(random.uniform(-ANGULO_SAQUE,ANGULO_SAQUE))
    direcao=random.choice([1,-1])
    b.vel.update(direcao*VEL_INICIAL*math.cos(angulo),VEL_INICIAL*math.sin(angulo))

def mover_jogador(jogador,b,keys,cima,baixo,dt):
    '''
    Move uma raquete de acordo com as teclas pressionadas, sem deixá-la entrar nas paredes.

    A raquete anda em passos pequenos e empurra a bola a cada passo, então
    nunca passa por dentro dela.
    '''

    direcao=0
    if keys[cima]:
        direcao=-1
    elif keys[baixo]:
        direcao=1

    alvo=jogador.rect.centery+direcao*VEL_JOGADOR*dt
    alvo=max(LIMITE_CIMA+jogador.rect.height/2,min(LIMITE_BAIXO-jogador.rect.height/2,alvo))
    deslocamento=alvo-jogador.rect.centery
    jogador.vel_y=deslocamento/dt if dt>0 else 0

    passos=max(1,math.ceil(abs(deslocamento)/PASSO_MAXIMO))
    inicio=jogador.rect.centery

    for i in range(1,passos+1):
        jogador.rect.centery=round(inicio+deslocamento*i/passos)

        if colidir_raquete(b,jogador):
            tocar('CJ')

        # Bola espremida entre a raquete e a parede: a parede segura a bola
        # e a raquete para encostada nela.
        if b.pos.y-b.raio<LIMITE_CIMA:
            b.pos.y=LIMITE_CIMA+b.raio
            jogador.rect.top=math.ceil(b.pos.y+b.raio)
            jogador.vel_y=0
            b.sync_rect()
            break

        if b.pos.y+b.raio>LIMITE_BAIXO:
            b.pos.y=LIMITE_BAIXO-b.raio
            jogador.rect.bottom=math.floor(b.pos.y-b.raio)
            jogador.vel_y=0
            b.sync_rect()
            break

def ponto_mais_proximo(rect,ponto):
    '''
    Retorna o ponto do retângulo mais próximo do ponto dado
    '''

    return pygame.math.Vector2(max(rect.left,min(rect.right,ponto.x)),
                               max(rect.top,min(rect.bottom,ponto.y)))

def toca(b,rect):
    '''
    Colisão entre a bola (um círculo) e um retângulo.
    Usar um círculo em vez do quadrado da sprite deixa as batidas nas quinas
    corretas: a bola só rebate quando a parte redonda encosta na raquete.
    '''

    return b.pos.distance_squared_to(ponto_mais_proximo(rect,b.pos))<b.raio**2

def rebater(b,jogador,lado):
    '''
    Rebate a bola na frente da raquete.
    O ângulo de saída depende só de onde a bola bateu: no centro ela volta reta,
    e quanto mais perto da ponta, mais inclinada ela sai (até ANGULO_MAXIMO).
    A cada rebatida a bola acelera um pouco.
    '''

    alcance=jogador.rect.height/2+b.raio
    deslocamento=(b.pos.y-jogador.rect.centery)/alcance
    deslocamento=max(-1,min(1,deslocamento))

    angulo=math.radians(deslocamento*ANGULO_MAXIMO)
    velocidade=min(b.vel.length()*ACELERACAO,VEL_MAXIMA)
    b.vel.update(lado*velocidade*math.cos(angulo),velocidade*math.sin(angulo))

def colidir_raquete(b,jogador):
    '''
    Trata a colisão da bola com uma raquete e retorna True se a bola rebateu.

    A colisão usa exatamente o que aparece na tela: o retângulo da sprite da
    raquete e o círculo da bola. A bola é sempre colocada encostada na raquete,
    do lado de fora, então ela nunca aparece dentro da sprite.

    - Na frente (ou na quina da frente): rebate de volta para o campo, com o
      ângulo dependendo do ponto de contato.
    - Em cima ou embaixo da raquete: a bola é desviada para cima ou para baixo
      e segue em direção ao gol. Se a raquete estiver vindo na direção dela,
      a bola sai mais rápida que a raquete, para não ser "carregada".

    A bola só rebate numa face se estiver se aproximando dela (levando em
    conta o movimento da raquete). Isso evita rebotes duplos.
    '''

    if not toca(b,jogador.rect):
        return False

    # lado=1 para a raquete da esquerda (rebate para a direita), -1 para a da direita
    lado=1 if jogador.rect.centerx<CENTRO[0] else -1
    frente=jogador.rect.right if lado==1 else jogador.rect.left

    # Velocidade vertical da bola vista por quem está na raquete
    rel_y=b.vel.y-jogador.vel_y

    if (b.pos.x-frente)*lado>=0:
        # Bateu na frente (ou na quina da frente)
        b.pos.x=frente+lado*b.raio
        b.sync_rect()

        if b.vel.x*lado>0:
            return False  # já está se afastando da raquete
        rebater(b,jogador,lado)

    elif b.pos.y<jogador.rect.centery:
        # Bateu em cima da raquete: a bola vai para cima
        b.pos.y=jogador.rect.top-b.raio
        b.sync_rect()

        if rel_y<=0:
            return False  # já está se afastando
        b.vel.y=-max(abs(b.vel.y),-jogador.vel_y*1.1)

    else:
        # Bateu embaixo da raquete: a bola vai para baixo
        b.pos.y=jogador.rect.bottom+b.raio
        b.sync_rect()

        if rel_y>=0:
            return False  # já está se afastando
        b.vel.y=max(abs(b.vel.y),jogador.vel_y*1.1)

    return True

def colidir_paredes(b):
    '''
    Rebate a bola nas paredes de cima e de baixo.
    A direção é definida (e não apenas invertida) para a bola nunca ficar presa na parede.
    '''

    if b.pos.y-b.raio<LIMITE_CIMA:
        b.pos.y=LIMITE_CIMA+b.raio
        b.vel.y=abs(b.vel.y)
        tocar('CP')

    elif b.pos.y+b.raio>LIMITE_BAIXO:
        b.pos.y=LIMITE_BAIXO-b.raio
        b.vel.y=-abs(b.vel.y)
        tocar('CP')

def mover_bola(b,jogadores,dt):
    '''
    Move a bola e trata as colisões com as paredes e as raquetes.

    O movimento é dividido em pequenos sub-passos para a bola nunca atravessar
    um objeto.
    '''

    distancia=b.vel.length()*dt
    passos=max(1,math.ceil(distancia/PASSO_MAXIMO))

    for _ in range(passos):
        # Recalculado a cada sub-passo, pois a velocidade muda nas colisões
        b.pos+=b.vel*dt/passos

        for jogador in jogadores:
            if colidir_raquete(b,jogador):
                tocar('CJ')

        colidir_paredes(b)
        b.sync_rect()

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
