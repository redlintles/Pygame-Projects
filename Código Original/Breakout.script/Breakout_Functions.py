import pygame
from pygame.locals import *
from sys import exit
from Breakout_Sprites import *
from random import choice as c
import os
import math
import random
from Gamelib import Sound_group
import pickle

pygame.init()
pygame.mixer.init()

fonte=pygame.font.SysFont('arial',27,True,True)

Som=pygame.mixer.Sound

# --- Constantes de física ---------------------------------------------------
# Todas as velocidades estão em pixels por SEGUNDO e são multiplicadas pelo
# tempo do quadro (dt). Assim o jogo roda na mesma velocidade em qualquer
# máquina, independente de quantos quadros por segundo ela consegue desenhar.

FPS=60
LARGURA,ALTURA=640,480

LINHAS,COLUNAS=7,9
TOTAL_BLOCOS=LINHAS*COLUNAS

VEL_INICIAL=280         # velocidade da bola no começo da partida
AUMENTO_BASE=20         # quanto a bola acelera a cada fileira (9 blocos) destruída, multiplicado pela dificuldade
VEL_RAQUETE=1200        # velocidade máxima da raquete indo atrás do mouse
ANGULO_MAXIMO=60        # ângulo máximo (graus, a partir da vertical) ao rebater na ponta da raquete
ANGULO_SAQUE=30         # ângulo máximo (graus) do lançamento inicial
PASSO_MAXIMO=4          # a bola nunca anda mais que isso por sub-passo (evita atravessar blocos)

with open('./Config.pck','rb') as arq:
    vol=pickle.load(arq)
    mute=vol<0.1

    # A dificuldade (1, 2 ou 3) controla o quanto a bola acelera.
    # Se o arquivo não tiver a dificuldade salva, usa a mais fácil.
    try:
        dificuldade=pickle.load(arq)
    except EOFError:
        dificuldade=1

    if dificuldade not in (1,2,3):
        dificuldade=1

Sons=Sound_group(vol,
    Colpar=Som('./Sons/ColPar.wav'),
    Colplayer=Som('./Sons/ColPlayer.wav'),
    Colrect=Som('./Sons/ColRect.wav'),
)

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

def texto_centralizado(tela,texto,y):
    '''
    Desenha um texto centralizado na horizontal, com o centro na altura y
    '''

    superficie=fonte.render(texto,True,(255,255,255))
    tela.blit(superficie,superficie.get_rect(center=(LARGURA//2,y)))

def velocidade_alvo(blocos_restantes):
    '''
    Calcula a velocidade da bola de acordo com quantas fileiras (de 9 blocos) já foram destruídas
    '''

    nivel=(TOTAL_BLOCOS-blocos_restantes)//COLUNAS
    return VEL_INICIAL+nivel*AUMENTO_BASE*dificuldade

def lancar(ball):
    '''
    Lança a bola para baixo, em direção ao jogador, com um ângulo aleatório
    '''

    angulo=math.radians(random.uniform(-ANGULO_SAQUE,ANGULO_SAQUE))
    ball.vel.update(VEL_INICIAL*math.sin(angulo),VEL_INICIAL*math.cos(angulo))

def ponto_mais_proximo(rect,ponto):
    '''
    Retorna o ponto do retângulo mais próximo do ponto dado
    '''

    return pygame.math.Vector2(max(rect.left,min(rect.right,ponto.x)),
                               max(rect.top,min(rect.bottom,ponto.y)))

def toca(ball,rect):
    '''
    Colisão entre a bola (um círculo) e um retângulo.
    Usar um círculo em vez do quadrado da sprite deixa as batidas nas quinas
    corretas: a bola só rebate quando a parte redonda encosta na raquete.
    '''

    return ball.pos.distance_squared_to(ponto_mais_proximo(rect,ball.pos))<ball.raio**2

def colidir_raquete(ball,player):
    '''
    Trata a colisão da bola com a raquete e retorna True se a bola rebateu.

    A colisão usa exatamente o que aparece na tela: o retângulo da sprite da
    raquete e o círculo da bola. A bola é sempre colocada encostada na raquete,
    do lado de fora, então ela nunca aparece dentro da sprite.

    - Em cima (ou na quina de cima): a bola sobe. O ângulo depende só do ponto
      de contato: no centro ela sobe reta, e quanto mais perto da ponta, mais
      inclinada (até ANGULO_MAXIMO).
    - Na lateral: a bola é rebatida para fora e continua caindo. Se a raquete
      estiver vindo na direção dela, a bola sai mais rápida que a raquete,
      para não ser "carregada".

    A bola só rebate numa face se estiver se aproximando dela (levando em
    conta o movimento da raquete). Isso evita rebotes duplos.
    '''

    if not toca(ball,player.rect):
        return False

    # Velocidade da bola vista por quem está na raquete
    rel_x=ball.vel.x-player.vel_x

    if ball.pos.y<=player.rect.top:
        # Bateu em cima (ou na quina de cima)
        ball.pos.y=player.rect.top-ball.raio
        ball.sync_rect()

        if ball.vel.y<=0:
            return False  # já está subindo

        alcance=player.rect.width/2+ball.raio
        deslocamento=(ball.pos.x-player.rect.centerx)/alcance
        deslocamento=max(-1,min(1,deslocamento))

        angulo=math.radians(deslocamento*ANGULO_MAXIMO)
        velocidade=ball.vel.length()
        ball.vel.update(velocidade*math.sin(angulo),-velocidade*math.cos(angulo))
        return True

    if ball.pos.x<player.rect.centerx:
        # Lateral esquerda: a bola vai para a esquerda
        ball.pos.x=player.rect.left-ball.raio
        ball.sync_rect()

        if rel_x<=0:
            return False  # já está se afastando
        ball.vel.x=-max(abs(ball.vel.x),-player.vel_x*1.1)

    else:
        # Lateral direita: a bola vai para a direita
        ball.pos.x=player.rect.right+ball.raio
        ball.sync_rect()

        if rel_x>=0:
            return False  # já está se afastando
        ball.vel.x=max(abs(ball.vel.x),player.vel_x*1.1)

    return True

def colidir_blocos(ball,gp_rect,eixo):
    '''
    Verifica se a bola bateu em algum bloco no eixo que acabou de se mover ('x' ou 'y').
    Destrói os blocos atingidos, empurra a bola para fora deles, inverte a direção
    naquele eixo e retorna quantos blocos foram destruídos.
    '''

    atingidos=pygame.sprite.spritecollide(ball,gp_rect,True)

    if not atingidos:
        return 0

    if eixo=='x':
        if ball.vel.x>0:
            ball.rect.right=min(b.rect.left for b in atingidos)
        else:
            ball.rect.left=max(b.rect.right for b in atingidos)
        ball.vel.x*=-1

    else:
        if ball.vel.y>0:
            ball.rect.bottom=min(b.rect.top for b in atingidos)
        else:
            ball.rect.top=max(b.rect.bottom for b in atingidos)
        ball.vel.y*=-1

    ball.sync_pos()
    tocar('Colrect')

    return len(atingidos)

def colidir_paredes(ball):
    '''
    Rebate a bola nas paredes da esquerda, da direita e de cima.
    A direção é definida (e não apenas invertida) para a bola nunca ficar presa na parede.
    '''

    bateu=False

    if ball.rect.left<0:
        ball.rect.left=0
        ball.vel.x=abs(ball.vel.x)
        bateu=True

    elif ball.rect.right>LARGURA:
        ball.rect.right=LARGURA
        ball.vel.x=-abs(ball.vel.x)
        bateu=True

    if ball.rect.top<0:
        ball.rect.top=0
        ball.vel.y=abs(ball.vel.y)
        bateu=True

    if bateu:
        ball.sync_pos()
        tocar('Colpar')

def mover_bola(ball,player,gp_rect,pontos,dt):
    '''
    Move a bola e trata todas as colisões. Retorna a pontuação atualizada.

    O movimento é dividido em pequenos sub-passos para a bola nunca atravessar
    um bloco, e cada eixo é resolvido separadamente: assim, uma batida na
    lateral de um bloco inverte o movimento horizontal, e uma batida em cima
    ou embaixo inverte o vertical.
    '''

    distancia=ball.vel.length()*dt
    passos=max(1,math.ceil(distancia/PASSO_MAXIMO))

    for _ in range(passos):
        passo=ball.vel*dt/passos
        quebrados=0

        ball.pos.x+=passo.x
        ball.sync_rect()
        quebrados+=colidir_blocos(ball,gp_rect,'x')

        ball.pos.y+=passo.y
        ball.sync_rect()
        quebrados+=colidir_blocos(ball,gp_rect,'y')

        colidir_paredes(ball)

        if colidir_raquete(ball,player):
            tocar('Colplayer')

        if quebrados:
            pontos+=quebrados
            # A cada fileira destruída a bola fica mais rápida
            ball.vel.scale_to_length(max(ball.vel.length(),velocidade_alvo(len(gp_rect))))

    return pontos

def bola_perdida(ball):
    '''
    Retorna True se a bola caiu pela parte de baixo da tela
    '''

    return ball.rect.top>ALTURA

def criarect(gp_rect):
    lcores=[x for x in range(8)]
    for i in range(LINHAS):
        cor=c(lcores)
        lcores.remove(cor)

        for j in range(COLUNAS):
            gp_rect.add(Rectangle((71*j,30*i),cor))

def define(x):
    '''
    Cria os blocos, a bola e a raquete. Se x for verdadeiro, mantém a pontuação (nova fase)
    '''

    gp_rect=pygame.sprite.Group()
    criarect(gp_rect)
    ball=Ball((320,300))
    lancar(ball)
    player=Player((320,450))
    gp_ball=pygame.sprite.Group() ; gp_ball.add(ball)
    gp_player=pygame.sprite.Group() ; gp_player.add(player)

    if x:
        return gp_rect,ball,player,gp_ball,gp_player

    pontos=0
    return gp_rect,ball,player,gp_ball,gp_player,pontos


def move_player(player,ball,dt):
    '''
    A raquete vai atrás do mouse com velocidade limitada (VEL_RAQUETE), sem sair da tela.

    Com a velocidade limitada a raquete não "teleporta": ela anda em passos
    pequenos e empurra a bola a cada passo, então nunca passa por dentro dela.
    '''

    metade=player.rect.width//2
    alvo=max(metade,min(LARGURA-metade,pygame.mouse.get_pos()[0]))

    limite=VEL_RAQUETE*dt
    deslocamento=max(-limite,min(limite,alvo-player.rect.centerx))
    player.vel_x=deslocamento/dt if dt>0 else 0

    passos=max(1,math.ceil(abs(deslocamento)/PASSO_MAXIMO))
    inicio=player.rect.centerx

    for i in range(1,passos+1):
        player.rect.centerx=round(inicio+deslocamento*i/passos)

        if colidir_raquete(ball,player):
            tocar('Colplayer')

        # Bola espremida entre a raquete e a parede: a parede segura a bola
        # e a raquete para encostada nela.
        if ball.pos.x-ball.raio<0:
            ball.pos.x=ball.raio
            player.rect.left=math.ceil(ball.pos.x+ball.raio)
            player.vel_x=0
            ball.sync_rect()
            break

        if ball.pos.x+ball.raio>LARGURA:
            ball.pos.x=LARGURA-ball.raio
            player.rect.right=math.floor(ball.pos.x-ball.raio)
            player.vel_x=0
            ball.sync_rect()
            break

def delete(*gps):
    for gp in gps:
        for sprite in gp:
            sprite.kill()
