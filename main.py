#!/usr/bin/env python3
#coding=utf-8

import time
from modularized_bhv_msgs.msg import CurrentStateMsg

UP = 'Up'

class StateMachine:

    def __init__(self):
        """
        Construtor da máquina de estados (Utility AI via Lista de Prioridades)
        """
        self.state = 'idle_march'
        self.enter_time = time.time()

        self.march_duration = 1.0
        self.idle_duration = 1.5

        # Flags internas (Privadas)
        self._game_playing = False
        self._walking_condition = False
        self._getting_up_condition = False
        self._kick_condition = False
        self._kick_done_condition = False   
        self._search_condition = False

        self.state_msg = CurrentStateMsg()

    def request_state_machine_update(self, ball_position, ball_close, ball_found, fall_state, 
                                     head_kick_check, kick_done, game_state):
        """
        Atualiza as condições da máquina de estados (agora recebendo o game_state)
        """
        # Atualiza todas as flags
        self.game_state_update(game_state)
        self.search_condition_update(ball_found)
        self.getting_up_condition_update(fall_state)
        self.walking_condition_update(ball_found, ball_close)
        self.kick_condition_update(head_kick_check, ball_close)
        self.kick_done_condition_update(kick_done)

        self.update_state()
        self.state_msg.current_state = str(self.state)
        return self.state_msg
    
    def change_state(self, new_state):
        if self.state != new_state:
            print(f'Transição feita: {self.state} -> {new_state}')
            self.state = new_state
            self.enter_time = time.time()

    def update_state(self):
        control_list = []
        
        # Tabela de Prioridades Dinâmicas
        class PRIORITY:
            GAME_PAUSED = 999      
            GETTING_UP = 100
            KICK_IN_PROGRESS = 95  
            SEARCHING = 90
            STABILIZATION = 85
            KICKING = 75           
            WALKING = 60
            POST_GETTING_UP = 40
            IDLE = 0               # Fallback

        # Game controle - (so o pause ate então)
        if not self._game_playing:
            control_list.append(('idle', PRIORITY.GAME_PAUSED))

        # Estabilização e inercia
        if self.state == 'idle_march' and (time.time() - self.enter_time) < self.march_duration:
            control_list.append(('idle_march', PRIORITY.STABILIZATION))
        elif self.state == 'idle' and (time.time() - self.enter_time) < self.idle_duration:
            control_list.append(('idle', PRIORITY.STABILIZATION))

        # Condições de jogo
        if self._getting_up_condition:
            control_list.append(('getting_up', PRIORITY.GETTING_UP))

        if self._kick_done_condition:
            control_list.append(('kicking', PRIORITY.KICK_IN_PROGRESS))

        if self._search_condition:
            control_list.append(('searching', PRIORITY.SEARCHING))

        if self.state == 'getting_up' and not self._getting_up_condition:
            control_list.append(('idle_march', PRIORITY.POST_GETTING_UP))

        if self._kick_condition:
            control_list.append(('kicking', PRIORITY.KICKING))
            
        if self._walking_condition:
            control_list.append(('walking', PRIORITY.WALKING))

        # Fallback de segurança
        control_list.append(('idle_march', PRIORITY.IDLE))

        # MAQUINA DE ESTADO POR PRIORIDADE ------
        max_val = -1
        novo_estado = self.state

        for estado, prioridade in control_list:
            if prioridade > max_val:
                max_val = prioridade
                novo_estado = estado

        self.change_state(novo_estado)


    # ----- FUNÇÕES UPDATE CONDITION -----
    def game_state_update(self, game_state):
        self._game_playing = (game_state == 3)

    def search_condition_update(self, ball_found):
        self._search_condition = not ball_found

    def getting_up_condition_update(self, fall_state):
        self._getting_up_condition = (fall_state != UP)

    def kick_done_condition_update(self, kick_done):
        self._kick_done_condition = kick_done

    def walking_condition_update(self, ball_found, ball_close):
        self._walking_condition = (ball_found and not ball_close)

    def kick_condition_update(self, head_kick_check, ball_close):
        self._kick_condition = (head_kick_check and ball_close)