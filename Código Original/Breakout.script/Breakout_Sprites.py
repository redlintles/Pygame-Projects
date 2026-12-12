import pygame
from pygame.locals import *
from sys import exit
from random import choice as c,shuffle as s

import os
import sys

pygame.init()

# Os arquivos do jogo (imagens, sons, configurações) ficam na mesma pasta deste
# script, ou na pasta do .exe quando o jogo é compilado com o cx_Freeze.
# Mudar o diretório de trabalho para lá permite abrir o jogo de qualquer lugar.
if getattr(sys,'frozen',False):
    os.chdir(os.path.dirname(sys.executable))
else:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

# os.path.join monta o caminho com a barra certa em qualquer sistema (Windows, Linux, macOS)
ss=pygame.image.load(os.path.join('Imagens','Breakout.png'))

class Rectangle(pygame.sprite.Sprite):
    def __init__(self,pos : tuple ,cor : int):
        pygame.sprite.Sprite.__init__(self)
        self.cor=cor
        self.loadimg()
        self.rect=self.image.get_rect()
        self.rect.topleft=pos

    def loadimg(self):
        self.img=[]
        for i in range(8):
            self.img.append(pygame.transform.scale(ss.subsurface((32*i,7),(32,11)),(68,25)))
    
        self.image=self.img[self.cor]

class Player(pygame.sprite.Sprite):
    def __init__(self,pos : tuple):
        pygame.sprite.Sprite.__init__(self)
        self.image=pygame.transform.scale(ss.subsurface((32*8,21),(32,11)),(32*3,11*3))
        self.rect=self.image.get_rect()
        self.rect.center=pos
        self.vel_x=0  # velocidade horizontal atual (pixels por segundo)

class Ball(pygame.sprite.Sprite):
    def __init__(self,pos : tuple):
        pygame.sprite.Sprite.__init__(self)
        self.image=ss.subsurface((32*9,0),(32,32))
        self.rect=self.image.get_rect()
        self.rect.center=pos

        # Posição e velocidade em ponto flutuante (pixels por segundo).
        # O rect só guarda inteiros, então a posição real fica aqui
        # e o rect é sincronizado a partir dela.
        self.pos=pygame.math.Vector2(pos)
        self.raio=self.rect.width/2  # a bola é tratada como um círculo nas colisões
        self.vel=pygame.math.Vector2(0,0)

    def sync_rect(self):
        '''
        Copia a posição em ponto flutuante para o rect da sprite
        '''

        self.rect.center=(round(self.pos.x),round(self.pos.y))

    def sync_pos(self):
        '''
        Copia a posição do rect para a posição em ponto flutuante (usado após corrigir uma colisão)
        '''

        self.pos.update(self.rect.center)

if __name__=='__main__':
    tela=pygame.display.set_mode((640,480))
    gp1=pygame.sprite.Group()
    x=[Rectangle((70*i,30*j),-1+j) for i in range(1,9) for j in range(1,8)]+[Player((320,450)),Ball((320,300))]

    for i in x:
        gp1.add(x)
    
    while True:
        tela.fill((0,0,0))
        for event in pygame.event.get():
            if event.type==QUIT:
                pygame.quit()
                exit()
        
        gp1.draw(tela)
        gp1.update()
        pygame.display.flip()
